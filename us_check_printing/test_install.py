# Copyright (c) 2026, UnifyXperts and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from us_check_printing.install import (
	TEMPLATE_DOCTYPE,
	add_to_accounting_sidebar,
	remove_from_accounting_sidebar,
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

	def test_uninstall_removes_the_templates_from_the_sidebar(self):
		add_to_accounting_sidebar()
		remove_from_accounting_sidebar()

		self.assertEqual(sidebar_rows(), [])

	def test_the_app_has_no_place_of_its_own_on_the_desk(self):
		self.assertEqual(frappe.get_hooks("add_to_apps_screen", app_name="us_check_printing"), [])
		self.assertEqual(
			frappe.get_hooks("code_only_modules", app_name="us_check_printing"),
			{"US Check Printing": ["Accounts"]},
		)


def sidebar_rows() -> list[frappe._dict]:
	return frappe.get_all(
		"Sidebar Item",
		filters={"parenttype": "Custom Sidebar", "link_to": TEMPLATE_DOCTYPE},
		fields=["parent", "item_type", "child", "added"],
	)
