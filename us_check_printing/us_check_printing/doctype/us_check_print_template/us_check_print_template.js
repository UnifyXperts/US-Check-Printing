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

	refresh: function (frm) {
		if (!frm.is_new()) {
			frm.add_custom_button(
				frm.doc.has_print_format ? __("Update Print Format") : __("Create Print Format"),
				function () {
					create_or_update_print_format(frm);
				}
			).addClass("btn-primary");
			$(frm.fields_dict.cheque_print_preview.wrapper).empty();
			const unit = UNIT_SUFFIX[frm.doc.unit] || "cm";

			let template = `
			<div style="position: relative; overflow-x: auto; height: ${get_preview_height(frm)}${unit};">
				<div id="cheque_preview"
					style="width: ${frm.doc.cheque_width}${unit};
					font-family: ${PREVIEW_FONTS[frm.doc.font_family] || "inherit"};
					font-size: ${frm.doc.font_size ? frm.doc.font_size + "pt" : "inherit"};
					height: ${frm.doc.cheque_height}${unit};
					background-repeat: no-repeat;
					background-size: cover;">

					<span style="top: ${frm.doc.date_dist_from_top_edge}${unit};
						left: ${frm.doc.date_dist_from_left_edge}${unit};
						position: absolute;">
						Date
					</span>

					<span style="top: ${frm.doc.check_ref_dist_from_top_edge}${unit};
						left: ${frm.doc.check_ref_dist_from_left_edge}${unit};
						position: absolute;">
						12345
					</span>

					<span style="top: ${frm.doc.payer_name_from_top_edge}${unit};
						left: ${frm.doc.payer_name_from_left_edge}${unit};
						position: absolute;">
						Payee Name
					</span>

					<span style="top: ${frm.doc.amt_in_words_from_top_edge}${unit};
						left: ${frm.doc.amt_in_words_from_left_edge}${unit};
						position: absolute;">
						Amount in Words
					</span>

					<span style="top: ${frm.doc.amt_in_figures_from_top_edge}${unit};
						left: ${frm.doc.amt_in_figures_from_left_edge}${unit};
						position: absolute;">
						1000
					</span>

					${get_optional_preview(frm, unit)}
				</div>
			</div>`;

			$(template).appendTo(frm.fields_dict.cheque_print_preview.wrapper);

			if (frm.doc.scanned_cheque) {
				$(frm.fields_dict.cheque_print_preview.wrapper)
					.find("#cheque_preview")
					.css("background-image", "url(" + frm.doc.scanned_cheque + ")");
			}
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
			if (!r.exc && !frm.doc.has_print_format) {
				frappe.model.sync(r.message);
				frappe.set_route("Form", r.message.doctype, r.message.name);
			} else {
				frappe.msgprint(__("Print settings updated"));
			}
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

// The parts that the Settings tab turns on, with sample text.
function get_optional_preview(frm, unit) {
	const doc = frm.doc;
	const at = (top, left) => `position: absolute; top: ${top}${unit}; left: ${left}${unit};`;
	let html = "";
	if (doc.print_payee_address) {
		html += `<span style="${at(
			doc.payee_address_from_top_edge,
			doc.payee_address_from_left_edge
		)}">
			Payee Name<br>4120 Harbor Way<br>Tacoma, WA 98421</span>`;
	}
	if (doc.print_memo) {
		html += `<span style="${at(doc.memo_from_top_edge, doc.memo_from_left_edge)}
			width: ${doc.memo_width}${unit}; overflow: hidden; white-space: nowrap;">Memo</span>`;
	}
	if (doc.signature) {
		html += `<img src="${encodeURI(doc.signature)}" alt=""
			style="${at(doc.signature_from_top_edge, doc.signature_from_left_edge)}
			width: ${doc.signature_width}${unit};">`;
	}
	return html;
}

// The positions count from the top of the check paper, and can fall below the check itself.
function get_preview_height(frm) {
	const tops = frm.meta.fields
		.filter((df) => df.fieldtype === "Float" && df.fieldname.endsWith("from_top_edge"))
		.map((df) => frm.doc[df.fieldname] || 0);
	const lowest = Math.max(frm.doc.cheque_height || 0, ...tops);
	return lowest + (frm.doc.unit === "Inches" ? 1 : 2.5);
}
