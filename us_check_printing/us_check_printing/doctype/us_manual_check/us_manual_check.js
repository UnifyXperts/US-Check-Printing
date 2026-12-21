// Copyright (c) 2026, UnifyXperts and contributors
// For license information, please see license.txt

frappe.ui.form.on("US Manual Check", {
	refresh: function (frm) {
		if (frm.doc.docstatus !== 1) return;
		frm.add_custom_button(__("Print Check Again"), function () {
			frappe
				.xcall(
					"us_check_printing.us_check_printing.doctype.us_manual_check.us_manual_check.get_check_html",
					{ name: frm.doc.name },
					"GET"
				)
				.then((html) => us_check_printing.print_check_html(html, frm.doc.check_number));
		});
	},
});
