# Copyright (c) 2026, UnifyXperts and contributors
# For license information, please see license.txt

"""Puts the check templates and the Manual Check page in the Accounting sidebar, and takes them out again.

The Accounting sidebar is ERPNext's own content, so the link goes in the site's layer over it,
where Frappe keeps the site's additions. They land at the end, in the Setup section.
"""

import frappe
from frappe.desk.doctype.custom_sidebar.address import lock_layer_writes
from frappe.desk.doctype.custom_sidebar.custom_sidebar import (
	add_site_sidebar_item,
	drop_layers_saying_nothing,
	forget_layers,
)

ACCOUNTING_MODULE = "Accounts"
TEMPLATE_DOCTYPE = "US Check Print Template"
MANUAL_CHECK_PAGE = "manual-check"
SIDEBAR_ITEMS = (
	{
		"type": "Link",
		"link_type": "DocType",
		"link_to": TEMPLATE_DOCTYPE,
		"label": "US Check Print Template",
		"icon": "printer-check",
		"child": 1,
	},
	{
		"type": "Link",
		"link_type": "Page",
		"link_to": MANUAL_CHECK_PAGE,
		"label": "Manual Check",
		"icon": "printer",
		"child": 1,
	},
)
SIDEBAR_LINKS = [item["link_to"] for item in SIDEBAR_ITEMS]


def after_install():
	add_to_accounting_sidebar()


def before_uninstall():
	remove_from_accounting_sidebar()
	delete_check_print_formats()


def add_to_accounting_sidebar():
	"""Add the app's links to the Accounting sidebar for the whole site. A link already there is kept."""
	if not frappe.db.exists("Module Def", ACCOUNTING_MODULE):
		return
	for item in SIDEBAR_ITEMS:
		add_site_sidebar_item(ACCOUNTING_MODULE, item)


def remove_from_accounting_sidebar():
	"""Remove every link of the app from the site's and the users' sidebar layers."""
	layers = get_layers_holding_the_links()
	if not layers:
		return

	lock_layer_writes()
	frappe.db.delete(
		"Sidebar Item",
		{
			"parenttype": "Custom Sidebar",
			"link_to": ["in", SIDEBAR_LINKS],
			"parent": ["in", [layer.name for layer in layers]],
		},
	)
	# The site layer may exist only for this link. A layer that a person arranged holds more.
	drop_layers_saying_nothing([layer.name for layer in layers if not layer.user])
	forget_layers(layers)


def delete_check_print_formats():
	"""Delete the Print Formats that the templates made.

	They call this app's print functions, so printing with them fails once the app is gone.
	"""
	templates = frappe.get_all(TEMPLATE_DOCTYPE, filters={"has_print_format": 1}, pluck="name")
	if not templates:
		return

	print_formats = frappe.get_all(
		"Print Format",
		filters={"name": ["in", templates], "doc_type": "Payment Entry", "standard": "No"},
		pluck="name",
	)
	for name in print_formats:
		frappe.delete_doc("Print Format", name, ignore_permissions=True, force=True)


def get_layers_holding_the_links() -> list[frappe._dict]:
	item = frappe.qb.DocType("Sidebar Item")
	layer = frappe.qb.DocType("Custom Sidebar")
	return (
		frappe.qb.from_(item)
		.join(layer)
		.on(item.parent == layer.name)
		.select(layer.name, layer.user)
		.distinct()
		.where((item.parenttype == "Custom Sidebar") & item.link_to.isin(SIDEBAR_LINKS))
		.run(as_dict=True)
	)
