# Copyright (c) 2026, UnifyXperts and Contributors
# See license.txt

import json

import frappe
from frappe.tests import IntegrationTestCase

from us_check_printing.us_check_printing.doctype.us_check_print_template.test_check_layout import (
	make_company,
)
from us_check_printing.us_check_printing.doctype.us_manual_check.us_manual_check import (
	get_default_company,
)
from us_check_printing.us_check_printing.page.manual_check.manual_check import (
	get_setup,
	preview_check,
	print_check,
)

TEMPLATE = "_Test Bank For Manual Check"

# The tests make their own company and use no bank account. The test records of these also make
# suppliers, which some sites refuse.
IGNORE_TEST_RECORD_DEPENDENCIES = ["Bank Account", "Company", "Currency"]


class TestUSManualCheck(IntegrationTestCase):
	def setUp(self):
		if not frappe.db.exists("US Check Print Template", TEMPLATE):
			frappe.get_doc(
				{"doctype": "US Check Print Template", "bank_name": TEMPLATE, "cheque_size": "Letter"}
			).insert()
		self.company = make_company()

	def make_values(self, **values) -> dict:
		return {
			"check_template": TEMPLATE,
			"check_number": "8563",
			"check_date": "2025-09-17",
			"amount": 2079.69,
			"payee": "JVR Industries",
			"payee_address": "100 W. Drullard Ave.\nLancaster, NY 14086",
			"bank_line": "1000 Arvest Business Checking (8338)",
			"references": [
				{
					"date": "2025-08-18",
					"doc_type": "Bill",
					"reference": "INV89972",
					"payment": 2079.69,
					"name": "x",
				}
			],
			**values,
		}

	def make_check(self, **values):
		return frappe.get_doc(
			{"doctype": "US Manual Check", "company": self.company, **self.make_values(**values)}
		)

	def test_print_saves_and_submits_the_check(self):
		frappe.db.set_default("company", self.company)
		company = get_default_company()

		result = print_check(json.dumps(self.make_values(check_number="9001")))

		check = frappe.get_doc("US Manual Check", result["name"])
		self.assertEqual(check.docstatus, 1)
		self.assertTrue(company)
		self.assertEqual(check.company, company)
		self.assertEqual(check.references[0].reference, "INV89972")
		self.assertIn("JVR Industries", result["html"])
		self.assertIn("1000 Arvest Business Checking (8338)", result["html"])

	def test_preview_saves_nothing(self):
		count = frappe.db.count("US Manual Check")

		html = preview_check(json.dumps(self.make_values(amount=None)))

		self.assertIn("Check Number:", html)
		self.assertEqual(frappe.db.count("US Manual Check"), count)

	def test_a_check_number_prints_once_for_a_template(self):
		self.make_check(check_number="9101").submit()

		second = self.make_check(check_number="9101")
		second.insert()
		self.assertRaises(frappe.ValidationError, second.submit)

		self.make_check(check_number="9102").submit()

	def test_amount_must_be_more_than_zero(self):
		self.assertRaises(frappe.ValidationError, self.make_check(amount=0).insert)

	def test_page_needs_the_manual_check_role(self):
		user = frappe.get_doc(
			{"doctype": "User", "email": "_test_manual_check@example.com", "first_name": "Check"}
		).insert()
		user.add_roles("Accounts User")

		with self.set_user(user.name):
			self.assertRaises(frappe.PermissionError, get_setup)
			self.assertRaises(frappe.PermissionError, print_check, json.dumps(self.make_values()))

		user.add_roles("Manual Check User")
		with self.set_user(user.name):
			self.assertIn(TEMPLATE, get_setup()["templates"])

	def test_page_takes_only_check_fields(self):
		values = self.make_values(docstatus=1, owner="x@example.com")

		html = preview_check(json.dumps(values))

		self.assertIn("JVR Industries", html)
		self.assertRaises(frappe.ValidationError, preview_check, json.dumps(["not", "a", "check"]))
