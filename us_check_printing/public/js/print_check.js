// Copyright (c) 2026, UnifyXperts and contributors
// For license information, please see license.txt

frappe.provide("us_check_printing");

// Opens the check HTML in a new window and prints it. The HTML sets its own page margins.
us_check_printing.print_check_html = function (html, title) {
	const win = window.open("", "_blank", "width=900,height=1000");
	if (!win) {
		frappe.msgprint(
			__("Allow pop-ups for this site, then print again."),
			__("Pop-up Blocked")
		);
		return;
	}
	win.document.write(`<!DOCTYPE html><html><head>
		<title>${frappe.utils.escape_html(__("Check {0}", [title || ""]))}</title>
		<style>body { margin: 0; font-family: Arial, sans-serif; font-size: 12px; }</style>
		</head><body>${html}</body></html>`);
	win.document.close();
	// A signature image must load before the print dialog opens. Some browsers fire no load
	// event for a written document, so a timer prints in that case.
	let printed = false;
	const print = () => {
		if (printed) return;
		printed = true;
		win.focus();
		win.print();
	};
	win.onload = print;
	setTimeout(print, 1500);
};
