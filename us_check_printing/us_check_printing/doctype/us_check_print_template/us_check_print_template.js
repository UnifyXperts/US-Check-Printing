// Copyright (c) 2026, UnifyXperts and contributors
// For license information, please see license.txt

const UNIT_SUFFIX = { Centimeters: "cm", Inches: "in" };
const CM_PER_INCH = 2.54;
// The same fonts and fallbacks as FONTS in check_layout.py.
const PREVIEW_FONTS = {
	Arial: "Arial, sans-serif",
	"Courier New": "'Courier New', monospace",
	Helvetica: "Helvetica, Arial, sans-serif",
	"Times New Roman": "'Times New Roman', serif",
	Verdana: "Verdana, sans-serif",
};

frappe.ui.form.on("US Check Print Template", {
	onload: function (frm) {
		frm.previous_unit = frm.doc.unit;
	},

	unit: function (frm) {
		convert_distances(frm, frm.previous_unit, frm.doc.unit);
		frm.previous_unit = frm.doc.unit;
	},

	onload_post_render: function (frm) {
		redraw_preview_on_change(frm);
	},

	refresh: function (frm) {
		if (!frm.is_new()) {
			// Saving updates an existing Print Format, so the button only creates the first one.
			if (!frm.doc.has_print_format) {
				frm.add_custom_button(__("Create Print Format"), function () {
					create_or_update_print_format(frm);
				}).addClass("btn-primary");
			}
			new CheckPreview(frm).render();
		}
	},
});

function create_or_update_print_format(frm) {
	frappe.call({
		method: "us_check_printing.us_check_printing.doctype.us_check_print_template.us_check_print_template.create_or_update_cheque_print_format",
		args: {
			template_name: frm.doc.name,
		},
		callback: function (r) {
			if (r.exc) return;
			frappe.model.sync(r.message);
			frappe.set_route("Form", r.message.doctype, r.message.name);
		},
	});
}

// Every Float field of the template is a distance, so a change of unit converts all of them.
function convert_distances(frm, from_unit, to_unit) {
	if (!from_unit || from_unit === to_unit) return;
	const factor = to_unit === "Inches" ? 1 / CM_PER_INCH : CM_PER_INCH;
	// Three decimals of an inch and two of a centimeter keep a round trip exact.
	const precision = to_unit === "Inches" ? 3 : 2;
	for (const df of frm.meta.fields) {
		if (df.fieldtype !== "Float" || !frm.doc[df.fieldname]) continue;
		frm.set_value(df.fieldname, flt(frm.doc[df.fieldname] * factor, precision));
	}
}

// Every setting changes the print, so the preview redraws on each change, before a save.
// Handlers belong to the DocType, not to one form, so they are added once.
let preview_listens = false;
function redraw_preview_on_change(frm) {
	if (preview_listens) return;
	preview_listens = true;
	for (const df of frm.meta.fields) {
		frappe.ui.form.on(frm.doctype, df.fieldname, (form) => {
			if (!form.is_new()) new CheckPreview(form).render();
		});
	}
}

// Sample text of the preview. The address matches the sample payee.
const SAMPLE = {
	payee: "Harbor Supply Co.",
	address: "4120 Harbor Way<br>Tacoma, WA 98421",
	check_number: "10482",
	amount: "1,234.50",
	words_system: "USD One Thousand Two Hundred Thirty-Four and Fifty Cents only.",
	words_dollars: "One Thousand Two Hundred Thirty-Four and 50/100",
	memo: "INV-7781, INV-7790",
	references: [
		["PINV-00042", "INV-7781", "1,500.00", "734.50"],
		["PINV-00057", "INV-7790", "500.00", "500.00"],
	],
};

// The same date formats as DATE_FORMATS in check_layout.py, in moment.js tokens.
const PREVIEW_DATE_FORMATS = { "MM/DD/YYYY": "MM/DD/YYYY", "Month D, YYYY": "MMMM D, YYYY" };

// The amount in figures takes asterisks up to this many characters, as in print_helpers.py.
const PROTECTED_AMOUNT_LENGTH = 14;

// Draws the check as check_layout.py prints it, with sample text, so every printed part shows.
class CheckPreview {
	constructor(frm) {
		this.frm = frm;
		this.doc = frm.doc;
		this.unit = UNIT_SUFFIX[frm.doc.unit] || "cm";
	}

	render() {
		const wrapper = $(this.frm.fields_dict.cheque_print_preview.wrapper).empty();
		$(`<div style="position: relative; overflow: auto; height: ${this.get_height()}${
			this.unit
		};">
			<div style="position: relative; width: ${this.doc.cheque_width}${this.unit};
				left: ${this.doc.horizontal_offset || 0}${this.unit};
				top: ${this.doc.vertical_offset || 0}${this.unit};">
				${this.make_content()}
			</div>
		</div>`).appendTo(wrapper);
	}

	make_content() {
		const stubs = this.doc.stubs || "Above and Below";
		let content = this.make_check();
		if (["Above and Below", "Above"].includes(stubs)) {
			content = this.make_stub(this.doc.table_1_distance_from_top_edge) + content;
		}
		if (["Above and Below", "Below"].includes(stubs)) {
			content += this.make_stub(this.doc.table_2_distance_from_top_edge);
		}
		return content;
	}

	make_check() {
		const doc = this.doc;
		const full_page = ["A4", "Letter"].includes(doc.cheque_size);
		const background = doc.scanned_cheque
			? `background-image: url('${encodeURI(doc.scanned_cheque)}');
				background-repeat: no-repeat; background-size: cover;`
			: "";
		return `<div style="position: relative; top: ${
			full_page ? doc.starting_position_from_top_edge || 0 : 0
		}${this.unit};
			font-family: ${PREVIEW_FONTS[doc.font_family] || "inherit"};
			font-size: ${doc.font_size ? doc.font_size + "pt" : "inherit"};">
			<div style="width: ${doc.cheque_width}${this.unit}; height: ${doc.cheque_height}${
			this.unit
		}; ${background}">
				${this.place(doc.date_dist_from_top_edge, doc.date_dist_from_left_edge, this.get_date())}
				${this.place(
					doc.check_ref_dist_from_top_edge,
					doc.check_ref_dist_from_left_edge,
					SAMPLE.check_number
				)}
				${this.place(doc.payer_name_from_top_edge, doc.payer_name_from_left_edge, SAMPLE.payee)}
				${this.place(
					doc.amt_in_words_from_top_edge,
					doc.amt_in_words_from_left_edge,
					this.get_amount_in_words(),
					`display: block; width: ${doc.amt_in_word_width}${this.unit};
					line-height: ${doc.amt_in_words_line_spacing}${this.unit}; word-wrap: break-word;`
				)}
				${this.place(
					doc.amt_in_figures_from_top_edge,
					doc.amt_in_figures_from_left_edge,
					this.get_amount_in_figures()
				)}
				${this.make_extras()}
			</div>
		</div>`;
	}

	// The parts that the Settings tab turns on.
	make_extras() {
		const doc = this.doc;
		let html = "";
		if (doc.print_payee_address) {
			html += this.place(
				doc.payee_address_from_top_edge,
				doc.payee_address_from_left_edge,
				`${SAMPLE.payee}<br>${SAMPLE.address}`,
				"line-height: 1.3;"
			);
		}
		if (doc.print_memo) {
			const memo = doc.memo_source === "Remarks" ? __("Payment remarks") : SAMPLE.memo;
			html += this.place(
				doc.memo_from_top_edge,
				doc.memo_from_left_edge,
				memo,
				`width: ${doc.memo_width}${this.unit}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;`
			);
		}
		if (doc.signature) {
			html += `<img src="${encodeURI(doc.signature)}" alt=""
				style="${this.at(doc.signature_from_top_edge, doc.signature_from_left_edge)}
				width: ${doc.signature_width}${this.unit};">`;
		}
		return html;
	}

	make_stub(top) {
		const reference = this.doc.stub_reference === "Supplier Invoice No" ? 1 : 0;
		const amount = this.doc.stub_shows_invoice_total ? 2 : 3;
		const rows = SAMPLE.references
			.map(
				(row) => `<tr><td>${row[reference]}</td><td>${this.get_date()}</td>
				<td>Purchase Invoice</td><td style="text-align:right;">${row[amount]}</td>
				<td style="text-align:right;">${row[3]}</td></tr>`
			)
			.join("");
		return `<div style="position: absolute; top: ${top || 0}${this.unit}; width: 100%;">
			<table style="width: 100%; border-collapse: collapse; font-size: 11px;">
				<thead><tr>
					<th style="text-align:left;">Reference</th><th style="text-align:left;">Date</th>
					<th style="text-align:left;">Description</th><th style="text-align:right;">Amount</th>
					<th style="text-align:right;">Net Amount</th>
				</tr></thead>
				<tbody>
					${rows}
					<tr><td colspan="5" style="height: 10px;"></td></tr>
					<tr><td><b>Check #</b></td><td><b>Date</b></td><td></td>
						<td style="text-align:right;"><b>Gross</b></td>
						<td style="text-align:right;"><b>Check Amount</b></td></tr>
					<tr><td>${SAMPLE.check_number}</td><td>${this.get_date()}</td>
						<td style="text-align:center;"><b>Totals →</b></td>
						<td style="text-align:right;">${SAMPLE.amount}</td>
						<td style="text-align:right;">${SAMPLE.amount}</td></tr>
				</tbody>
			</table>
		</div>`;
	}

	get_date() {
		const format = PREVIEW_DATE_FORMATS[this.doc.date_format];
		const today = frappe.datetime.get_today();
		return format ? moment(today).format(format) : frappe.datetime.str_to_user(today);
	}

	get_amount_in_words() {
		const words =
			this.doc.amount_in_words_format === "Dollars and xx/100"
				? SAMPLE.words_dollars
				: SAMPLE.words_system;
		if (!this.doc.protect_amount) return words;
		// The same markup as PROTECTED_WORDS in check_layout.py.
		return `<span style="display:block; position:relative; overflow:hidden;">
			<span style="visibility:hidden;">${words}</span>
			<span style="position:absolute; top:0; left:0; right:0;">${words}
				<span style="word-break:break-all;">${"*".repeat(200)}</span></span>
		</span>`;
	}

	get_amount_in_figures() {
		const symbol = this.doc.show_currency_symbol ? "$" : "";
		if (!this.doc.protect_amount) return `${symbol} ${SAMPLE.amount}`.trim();
		const fill = Math.max(PROTECTED_AMOUNT_LENGTH - symbol.length - SAMPLE.amount.length, 0);
		return symbol + "*".repeat(fill) + SAMPLE.amount;
	}

	place(top, left, html, style = "") {
		return `<span style="${this.at(top, left)} ${style}">${html}</span>`;
	}

	at(top, left) {
		return `position: absolute; top: ${top || 0}${this.unit}; left: ${left || 0}${this.unit};`;
	}

	// Positions count from the top of the paper and can fall below the check. A stub needs room for its rows.
	get_height() {
		const doc = this.doc;
		const tops = this.frm.meta.fields
			.filter((df) => df.fieldtype === "Float" && df.fieldname.endsWith("from_top_edge"))
			.map((df) => doc[df.fieldname] || 0);
		const start = ["A4", "Letter"].includes(doc.cheque_size)
			? doc.starting_position_from_top_edge || 0
			: 0;
		const lowest =
			Math.max(start + (doc.cheque_height || 0), ...tops) + (doc.vertical_offset || 0);
		return lowest + (doc.unit === "Inches" ? 2 : 5);
	}
}
