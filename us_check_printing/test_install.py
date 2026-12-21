# Copyright (c) 2026, UnifyXperts and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from us_check_printing.install import (
	MANUAL_CHECK_PAGE,
	TEMPLATE_DOCTYPE,
	add_to_accounting_sidebar,
	delete_check_print_formats,
	remove_from_accounting_sidebar,
)
from us_check_printing.us_check_printing.doctype.us_check_print_template.us_check_print_template import (
	create_or_update_cheque_print_format,
)


class TestInstall(IntegrationTestCase):
	def test_adds_the_templates_to_the_accounting_sidebar_once(self):
		remove_from_accounting_sidebar()
		self.assertEqual(sidebar_rows(), [])

		add_to_accounting_sidebar()
		add_to_accounting_sidebar()

		rows = sidebar_rows()
		self.assertEqual(len(rows), 1)
		self.assertEqual((rows[0].item_type, rows[0].child, rows[0].added), ("DocType", 1, 1))
		self.assertEqual(frappe.db.get_value("Custom Sidebar", rows[0].parent, "module"), "Accounts")
		pages = sidebar_rows(MANUAL_CHECK_PAGE)
		self.assertEqual(len(pages), 1)
		self.assertEqual(pages[0].item_type, "Page")

	def test_uninstall_removes_the_templates_from_the_sidebar(self):
		add_to_accounting_sidebar()
		remove_from_accounting_sidebar()

		self.assertEqual(sidebar_rows(), [])
		self.assertEqual(sidebar_rows(MANUAL_CHECK_PAGE), [])

	def test_uninstall_deletes_the_check_print_formats_only(self):
		template = frappe.get_doc(
			{"doctype": TEMPLATE_DOCTYPE, "bank_name": "_Test Bank For Uninstall", "cheque_size": "Regular"}
		).insert()
		create_or_update_cheque_print_format(template.name)
		other = frappe.get_doc(
			{
				"doctype": "Print Format",
				"name": "_Test Payment Layout",
				"doc_type": "Payment Entry",
				"standard": "No",
				"custom_format": 1,
				"print_format_type": "Jinja",
				"html": "<p>Payment</p>",
			}
		).insert()

		delete_check_print_formats()

		self.assertFalse(frappe.db.exists("Print Format", template.name))
		self.assertTrue(frappe.db.exists("Print Format", other.name))

	def test_the_app_has_no_place_of_its_own_on_the_desk(self):
		self.assertEqual(frappe.get_hooks("add_to_apps_screen", app_name="us_check_printing"), [])
		self.assertEqual(
			frappe.get_hooks("code_only_modules", app_name="us_check_printing"),
			{"US Check Printing": ["Accounts"]},
		)


def sidebar_rows(link_to: str = TEMPLATE_DOCTYPE) -> list[frappe._dict]:
	return frappe.get_all(
		"Sidebar Item",
		filters={"parenttype": "Custom Sidebar", "link_to": link_to},
		fields=["parent", "item_type", "child", "added"],
	)
