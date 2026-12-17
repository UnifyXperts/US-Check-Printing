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
			<div style="position: relative; overflow-x: scroll;">
				<div id="cheque_preview"
					style="width: ${frm.doc.cheque_width}${unit};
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
	for (const df of frm.meta.fields) {
		if (df.fieldtype !== "Float" || !frm.doc[df.fieldname]) continue;
		frm.set_value(df.fieldname, flt(frm.doc[df.fieldname] * factor, 3));
	}
}
