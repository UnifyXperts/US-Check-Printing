# Copyright (c) 2026, UnifyXperts and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from us_check_printing.us_check_printing.doctype.us_check_print_template.us_check_print_template import (
	create_or_update_cheque_print_format,
)

# On IntegrationTestCase, the doctype test records and all
# link-field test record dependencies are recursively loaded
# Use these module variables to add/remove to/from that list
EXTRA_TEST_RECORD_DEPENDENCIES = []  # eg. ["User"]
IGNORE_TEST_RECORD_DEPENDENCIES = []  # eg. ["User"]


class IntegrationTestUSCheckPrintTemplate(IntegrationTestCase):
	"""
	Integration tests for USCheckPrintTemplate.
	Use this class for testing interactions between multiple components.
	"""

	def make_template(self, bank_name="_Test Bank For Cheque Printing"):
		if frappe.db.exists("US Check Print Template", bank_name):
			return frappe.get_doc("US Check Print Template", bank_name)

		template = frappe.get_doc(
			{
				"doctype": "US Check Print Template",
				"bank_name": bank_name,
				"cheque_size": "Regular",
				"cheque_width": 21.50,
				"cheque_height": 9.00,
			}
		)
		template.insert(ignore_permissions=True)
		return template

	def test_creates_print_format_on_first_call(self):
		template = self.make_template()
		self.assertFalse(frappe.db.exists("Print Format", template.name))

		result = create_or_update_cheque_print_format(template.name)

		self.assertEqual(result.doctype, "Print Format")
		self.assertEqual(result.name, template.name)
		self.assertEqual(result.doc_type, "Payment Entry")
		self.assertEqual(result.print_format_type, "Jinja")
		self.assertIn(f"width:{template.cheque_width}cm", result.html)

		# has_print_format should now be flagged on the template
		self.assertEqual(frappe.db.get_value("US Check Print Template", template.name, "has_print_format"), 1)

	def test_updates_existing_print_format_instead_of_duplicating(self):
		template = self.make_template("_Test Bank For Cheque Printing Update")
		create_or_update_cheque_print_format(template.name)

		# change a layout value and re-run - should update the same Print Format, not create a new one
		frappe.db.set_value("US Check Print Template", template.name, "cheque_width", 25.00)
		template.reload()

		result = create_or_update_cheque_print_format(template.name)

		self.assertEqual(frappe.db.count("Print Format", {"name": template.name}), 1)
		self.assertIn("width:25.0cm", result.html)

	def test_unauthorized_user_cannot_generate_print_format(self):
		template = self.make_template("_Test Bank For Cheque Printing Permission")

		unauthorized_user = "test_no_access@example.com"
		if not frappe.db.exists("User", unauthorized_user):
			frappe.get_doc(
				{
					"doctype": "User",
					"email": unauthorized_user,
					"first_name": "No Access",
					"send_welcome_email": 0,
					"roles": [{"role": "Sales User"}],
				}
			).insert(ignore_permissions=True)

		with self.set_user(unauthorized_user):
			self.assertRaises(
				frappe.PermissionError,
				create_or_update_cheque_print_format,
				template.name,
			)

		# confirm nothing was created by the blocked call
		self.assertFalse(frappe.db.exists("Print Format", template.name))

	def test_accepts_only_post(self):
		self.assertEqual(
			frappe.allowed_http_methods_for_whitelisted_func[create_or_update_cheque_print_format], ("POST",)
		)

	def test_keeps_a_print_format_of_another_doctype(self):
		name = "_Test Bank For Cheque Printing Clash"
		frappe.get_doc(
			{
				"doctype": "Print Format",
				"name": name,
				"doc_type": "Sales Invoice",
				"standard": "No",
				"custom_format": 1,
				"print_format_type": "Jinja",
				"html": "<p>Sales Invoice layout</p>",
			}
		).insert(ignore_permissions=True)
		template = self.make_template(name)

		self.assertRaises(frappe.ValidationError, create_or_update_cheque_print_format, template.name)
		self.assertEqual(frappe.db.get_value("Print Format", name, "html"), "<p>Sales Invoice layout</p>")
		self.assertEqual(frappe.db.get_value("US Check Print Template", name, "has_print_format"), 0)

	def test_stub_formats_amounts_and_dates(self):
		template = self.make_template("_Test Bank For Cheque Printing Stub")
		html = create_or_update_cheque_print_format(template.name).html

		self.assertIn('row.get_formatted("allocated_amount", doc)', html)
		self.assertIn('doc.get_formatted("total_allocated_amount")', html)
		self.assertIn('doc.get_formatted("paid_amount")', html)
		self.assertIn("reference_dates.get((row.reference_doctype, row.reference_name)", html)
		self.assertNotIn("row.allocated_amount or", html)
		# The stub prints above and below the check.
		self.assertEqual(html.count("<b>Check Amount</b>"), 2)

	def test_saving_the_template_updates_its_print_format(self):
		template = self.make_template("_Test Bank For Cheque Printing Save")
		create_or_update_cheque_print_format(template.name)
		template.reload()

		template.cheque_width = 19.25
		template.save()

		self.assertIn("width:19.25cm", frappe.db.get_value("Print Format", template.name, "html"))

	def test_only_managers_change_the_templates(self):
		template = self.make_template("_Test Bank For Cheque Printing Roles")

		with self.set_user(make_user("test_check_accounts_user@example.com", "Accounts User")):
			self.assertTrue(frappe.has_permission("US Check Print Template", "read", doc=template.name))
			self.assertTrue(frappe.has_permission("US Check Print Template", "print", doc=template.name))
			self.assertFalse(frappe.has_permission("US Check Print Template", "write", doc=template.name))
			self.assertFalse(frappe.has_permission("US Check Print Template", "create"))

		with self.set_user(make_user("test_check_accounts_manager@example.com", "Accounts Manager")):
			self.assertTrue(frappe.has_permission("US Check Print Template", "write", doc=template.name))

	def test_a_new_unit_converts_the_distances_once(self):
		template = self.make_template("_Test Bank For Cheque Printing Unit")
		template.reload()

		# As Data Import does: only the unit changes.
		template.unit = "Inches"
		template.save()
		self.assertEqual((template.cheque_width, template.cheque_height), (8.465, 3.543))

		# As the form does: it sends the unit with the distances it converted.
		template.update({"unit": "Centimeters", "cheque_width": 21.5, "cheque_height": 9.0})
		template.save()
		self.assertEqual((template.cheque_width, template.cheque_height), (21.5, 9.0))


def make_user(email: str, role: str) -> str:
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "Check Test",
				"send_welcome_email": 0,
				"roles": [{"role": role}],
			}
		).insert(ignore_permissions=True)
	return email
