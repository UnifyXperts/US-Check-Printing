// Copyright (c) 2026, UnifyXperts and contributors
// For license information, please see license.txt

const UNIT_SUFFIX = { Centimeters: "cm", Inches: "in" };
const CM_PER_INCH = 2.54;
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
			draw_preview(frm);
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
			if (!form.is_new()) draw_preview(form);
		});
	}
}

// A change of unit sets every distance at once, so the drawing waits for the last change.
function draw_preview(frm) {
	frm.check_preview = frm.check_preview || new CheckPreview(frm);
	frm.check_preview.render_soon();
}

// Draws the check with the print's own layout, filled with sample values, so the preview
// shows every part that prints, where it prints.
class CheckPreview {
	constructor(frm) {
		this.frm = frm;
		this.request = 0;
		this.render_soon = frappe.utils.debounce(() => this.render(), 300);
	}

	render() {
		// A reply that comes after a newer request is old, so it is ignored.
		const request = ++this.request;
		frappe
			.xcall(
				"us_check_printing.us_check_printing.doctype.us_check_print_template.us_check_print_template.get_preview_html",
				{ template: JSON.stringify(this.frm.doc) }
			)
			.then((html) => {
				if (request === this.request) this.show(html);
			});
	}

	show(html) {
		const doc = this.frm.doc;
		const unit = UNIT_SUFFIX[doc.unit] || "cm";
		$(this.frm.fields_dict.cheque_print_preview.wrapper).html(`
			<div style="position: relative; overflow: auto; height: ${this.get_height()}${unit};">
				${this.make_scanned_check(unit)}
				<div style="position: relative;">${html}</div>
			</div>`);
	}

	// The scanned check goes behind the print, where the check prints, to line the two up.
	make_scanned_check(unit) {
		const doc = this.frm.doc;
		if (!doc.scanned_cheque) return "";
		const top = (this.get_check_top() + (doc.vertical_offset || 0)).toFixed(3);
		return `<div style="position: absolute; top: ${top}${unit}; left: ${
			doc.horizontal_offset || 0
		}${unit};
			width: ${doc.cheque_width}${unit}; height: ${doc.cheque_height}${unit};
			background: url('${encodeURI(doc.scanned_cheque)}') no-repeat; background-size: cover;"></div>`;
	}

	get_check_top() {
		const doc = this.frm.doc;
		return ["A4", "Letter"].includes(doc.cheque_size)
			? doc.starting_position_from_top_edge || 0
			: 0;
	}

	// Positions count from the top of the paper and can fall below the check. A stub needs room for its rows.
	get_height() {
		const doc = this.frm.doc;
		const tops = this.frm.meta.fields
			.filter((df) => df.fieldtype === "Float" && df.fieldname.endsWith("from_top_edge"))
			.map((df) => doc[df.fieldname] || 0);
		const stub_bottom =
			Math.max(
				doc.table_1_distance_from_top_edge || 0,
				doc.table_2_distance_from_top_edge || 0
			) + (doc.stub_footer_from_top || 0);
		const lowest = Math.max(
			this.get_check_top() + (doc.cheque_height || 0),
			stub_bottom,
			...tops
		);
		return lowest + (doc.vertical_offset || 0) + (doc.unit === "Inches" ? 1 : 2.5);
	}
}
