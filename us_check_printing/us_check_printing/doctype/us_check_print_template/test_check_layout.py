# Copyright (c) 2026, UnifyXperts and Contributors
# See license.txt

import json

import frappe
from frappe.tests import IntegrationTestCase

from us_check_printing.check_values import CheckValues, get_value_options
from us_check_printing.print_helpers import (
	amount_in_capitals,
	amount_in_figures,
	get_bank_line,
	get_payee_address_lines,
	get_reference_dates,
	us_check_amount_in_words,
)
from us_check_printing.us_check_printing.doctype.us_check_print_template.check_layout import (
	PAGE_STYLE,
	CheckLayout,
	make_print_format_html,
)
from us_check_printing.us_check_printing.doctype.us_check_print_template.us_check_print_template import (
	get_preview_html,
)


class TestCheckLayout(IntegrationTestCase):
	def test_print_format_collects_the_values_then_prints_them(self):
		html = make_print_format_html(make_template())

		options = json.dumps(get_value_options(make_template()))
		self.assertIn(f"{{% set check = us_check_values(doc, {options}) %}}", html)
		for value in ("check.date", "check.check_number", "check.payee", "check.amount_in_words"):
			self.assertIn("{{ " + value + " }}", html)
		self.assertIn("left:0.0cm; top:0.0cm;", html)
		self.assertEqual(html.count("<thead>"), 2)
		for part in ("check.payee_address", "check.memo", "<img", "font-family"):
			self.assertNotIn(part, html)

	def test_page_margins_are_removed_only_on_paper(self):
		screen_style, print_style = PAGE_STYLE.split("@media print {")

		self.assertNotIn("margin: 0 !important", screen_style)
		self.assertIn("padding: 0 !important", screen_style)
		self.assertIn("margin: 0 !important", print_style)

	def test_stub_columns_match_a_us_remittance_stub(self):
		html = make_print_format_html(make_template())

		headers = ["Date", "Doc Type", "Reference", "Supplied By", "Original Amt.", "Balance Due", "Payment"]
		positions = [html.index(f">{header}</th>") for header in headers]
		self.assertEqual(positions, sorted(positions))
		self.assertIn("{{ check.bank_line }}", html)
		self.assertIn("{{ check.check_amount }}", html)

	def test_check_number_prints_on_the_last_stub_only(self):
		html = make_print_format_html(make_template(stub_footer_from_top=7.7))

		self.assertEqual(html.count("Check Number:"), 1)
		self.assertGreater(html.index("Check Number:"), html.rindex("<thead>"))
		self.assertIn("top:7.7cm; left:0; right:0;", html)
		self.assertEqual(make_print_format_html(make_template(stubs="Above")).count("Check Number:"), 1)
		self.assertNotIn("<thead>", make_print_format_html(make_template(stubs="None")))

	def test_inches_and_offsets(self):
		html = make_print_format_html(
			make_template(unit="Inches", horizontal_offset=0.1, vertical_offset=-0.05, cheque_width=8.5)
		)

		self.assertIn("left:0.1in; top:-0.05in;", html)
		self.assertIn("width:8.5in;", html)
		self.assertNotIn("8.5cm", html)

	def test_fields_near_the_right_edge_keep_the_page_width(self):
		html = make_print_format_html(make_template(cheque_width=21.59, check_ref_dist_from_left_edge=18.85))

		self.assertIn("left:18.85cm;", html)
		self.assertNotIn("min-width", html)

	def test_check_number_prints_on_the_check_by_default(self):
		html = make_print_format_html(make_template(check_ref_dist_from_left_edge=18.85))

		self.assertIn("left:18.85cm;", html)
		self.assertEqual(html.count("{{ check.check_number }}"), 2)

	def test_check_number_off_prints_it_on_the_last_stub_only(self):
		html = make_print_format_html(
			make_template(print_check_number=0, check_ref_dist_from_left_edge=18.85)
		)

		self.assertNotIn("left:18.85cm;", html)
		self.assertEqual(html.count("{{ check.check_number }}"), 1)
		self.assertIn("Check Number:", html)

	def test_font_applies_to_the_check_and_the_stubs(self):
		html = make_print_format_html(make_template(font_family="Courier New", font_size=11))

		style = "font-family:'Courier New', monospace; font-size:11pt;"
		self.assertIn(style, html)
		self.assertLess(html.index(style), html.index("<thead>"))

	def test_protected_words_take_asterisks(self):
		self.assertIn("*" * 200, make_print_format_html(make_template(protect_amount=1)))

	def test_optional_parts(self):
		html = make_print_format_html(
			make_template(print_payee_address=1, print_memo=1, signature="/private/files/sig.png")
		)

		self.assertIn("{{ check.payee_address }}", html)
		self.assertIn("{{ check.memo }}", html)
		self.assertIn('<img src="/private/files/sig.png"', html)

	def test_options_take_only_known_values(self):
		options = get_value_options(
			make_template(
				amount_in_words_format="{{ evil }}",
				stub_reference="x",
				memo_source="Remarks",
				date_format="MM/DD/YYYY",
			)
		)

		self.assertEqual(options["words"], "System Format")
		self.assertEqual(options["reference"], "Document Name")
		self.assertEqual(options["memo"], "Remarks")
		self.assertEqual(options["date_format"], "mm/dd/yyyy")

	def test_signature_must_be_private(self):
		for url in ("/files/sig.png", '/private/files/a".png', "/private/files/{{x}}.png"):
			template = make_template(bank_name="_Test Bank For Check Signature", signature=url)
			self.assertRaises(frappe.ValidationError, template.insert)

	def test_preview_prints_sample_values_with_the_unsaved_settings(self):
		template = make_template(amount_in_words_format="Capitals and xx/100", signature="/files/x.png")

		html = get_preview_html(json.dumps(template.as_dict(), default=str))

		self.assertIn("TWO THOUSAND SEVENTY NINE AND 69/100", html)
		self.assertIn("INV89972", html)
		self.assertNotIn("<img", html)

	def test_preview_puts_no_form_text_into_the_jinja(self):
		template = make_template(cheque_width="{{ 7 * 7 }}", memo_width="{{ 6 * 6 }}", print_memo=1)
		template.font_size = "{{ 5 * 5 }}"

		html = get_preview_html(json.dumps(template.as_dict(), default=str))

		self.assertIn("width:0.0cm;", html)
		for result in ("49", "36", "25pt"):
			self.assertNotIn(result, html)


class TestCheckValues(IntegrationTestCase):
	def test_payment_entry_values(self):
		supplier = make_supplier()
		payment = frappe.new_doc("Payment Entry")
		payment.update(
			{
				"company": None,
				"party_type": "Supplier",
				"party": supplier,
				"party_name": "<b>Cascade & Co</b>",
				"reference_no": "8563",
				"reference_date": "2025-09-17",
				"base_paid_amount": 2079.69,
				"remarks": "Paid <in full>",
			}
		)
		payment.append(
			"references",
			{
				"reference_doctype": "Purchase Invoice",
				"reference_name": "_Test PINV None",
				"bill_no": "INV<89972>",
				"total_amount": 2079.69,
				"outstanding_amount": 2079.69,
				"allocated_amount": 2079.69,
			},
		)
		options = get_value_options(
			make_template(
				amount_in_words_format="Capitals and xx/100",
				date_format="MM/DD/YYYY",
				stub_reference="Supplier Invoice No",
				show_currency_symbol=0,
				protect_amount=1,
				memo_source="Remarks",
			)
		)

		check = CheckValues(options).from_payment_entry(payment)

		self.assertEqual(check.date, "09/17/2025")
		self.assertEqual(check.check_number, "8563")
		self.assertEqual(check.payee, "&lt;b&gt;Cascade &amp; Co&lt;/b&gt;")
		self.assertEqual(check.amount_in_words, "TWO THOUSAND SEVENTY NINE AND 69/100")
		self.assertEqual(check.amount_in_figures, "******2,079.69")
		self.assertEqual(check.memo, "Paid &lt;in full&gt;")
		self.assertIn("4120 Harbor Way<br>Tacoma, WA 98421", check.payee_address)
		row = check.references[0]
		self.assertEqual((row["doc_type"], row["reference"]), ("Bill", "INV&lt;89972&gt;"))
		self.assertEqual(row["supplied_by"], supplier)
		self.assertEqual((row["original_amount"], row["balance_due"]), ("2,079.69", "2,079.69"))

	def test_manual_check_values(self):
		check = frappe.get_doc(
			{
				"doctype": "US Manual Check",
				"check_date": "2025-09-17",
				"check_number": "8563",
				"payee": "JVR Industries",
				"payee_address": "100 W. Drullard Ave.\nLancaster, NY 14086",
				"amount": 2079.69,
				"bank_line": "1000 Arvest Business Checking (8338)",
				"references": [{"doc_type": "Bill", "reference": "INV89972", "payment": 2079.69}],
			}
		)

		values = CheckValues(get_value_options(make_template())).from_manual_check(check)

		self.assertEqual(
			values.payee_address, "JVR Industries<br>100 W. Drullard Ave.<br>Lancaster, NY 14086"
		)
		self.assertEqual(values.bank_line, "1000 Arvest Business Checking (8338)")
		self.assertEqual(values.check_amount, "2,079.69")
		self.assertEqual(values.references[0]["balance_due"], "")

	def test_template_renders_the_values(self):
		template = make_template(stubs="Below")
		values = CheckValues(get_value_options(template)).make_sample()

		html = frappe.render_template(CheckLayout(template).make_body(), {"check": values})

		self.assertIn("Harbor Supply Co.", html)
		self.assertIn("Check Number:", html)
		self.assertNotIn("{{", html)


class TestPrintHelpers(IntegrationTestCase):
	def test_amount_in_words(self):
		cases = {
			1237.05: "One Thousand Two Hundred Thirty-Seven and 05/100",
			0.5: "Zero and 50/100",
			7: "Seven and 00/100",
			1000000: "One Million and 00/100",
			21.995: "Twenty-Two and 00/100",
		}
		for amount, words in cases.items():
			self.assertEqual(us_check_amount_in_words(amount), words)

	def test_amount_in_capitals(self):
		self.assertEqual(amount_in_capitals(2079.69), "TWO THOUSAND SEVENTY NINE AND 69/100")
		self.assertEqual(amount_in_capitals(21.5), "TWENTY ONE AND 50/100")

	def test_amount_in_figures(self):
		self.assertEqual(amount_in_figures(1237.05), "1,237.05")
		self.assertEqual(amount_in_figures(1237.05, "$"), "$ 1,237.05")
		self.assertEqual(amount_in_figures(1237.05, "", True), "******1,237.05")
		self.assertEqual(amount_in_figures(2079.69, "$", True), "$*****2,079.69")

	def test_payee_address_lines(self):
		supplier = make_supplier()

		# Without a company the country prints, as for a payee abroad.
		self.assertEqual(
			get_payee_address_lines("Supplier", supplier, None),
			["4120 Harbor Way", "Tacoma, WA 98421", "United States"],
		)
		self.assertEqual(get_payee_address_lines("Supplier", None, None), [])

	def test_bank_line(self):
		account = frappe.get_all(
			"Account", filters={"is_group": 0, "company": make_company()}, pluck="name", limit=1
		)[0]
		frappe.db.set_value("Account", account, "account_number", "1000")
		name = frappe.get_cached_value("Account", account, "account_name")

		self.assertEqual(get_bank_line(account, None), f"1000 {name}")
		self.assertEqual(get_bank_line(None, None), "")

	def test_reference_dates_skip_what_they_cannot_date(self):
		references = [
			frappe._dict(reference_doctype="Purchase Order", reference_name="_Test PO None"),
			frappe._dict(reference_doctype="ToDo", reference_name="_Test ToDo None"),
		]

		self.assertEqual(get_reference_dates(references), {})


def make_template(bank_name="_Test Bank For Check Layout", **values):
	template = frappe.new_doc("US Check Print Template")
	template.update({"bank_name": bank_name, "cheque_size": "Regular", **values})
	return template


def make_company() -> str:
	"""Return a US test company with its chart of accounts. A fresh test site has no company."""
	name = "_Test Check Company"
	# A company makes a transit warehouse. Its type comes from the setup wizard, which a test
	# site skips.
	if not frappe.db.exists("Warehouse Type", "Transit"):
		frappe.get_doc({"doctype": "Warehouse Type", "name": "Transit"}).insert()
	if not frappe.db.exists("Company", name):
		frappe.get_doc(
			{
				"doctype": "Company",
				"company_name": name,
				"abbr": "_TCC",
				"default_currency": "USD",
				"country": "United States",
			}
		).insert()
	return name


def make_supplier() -> str:
	# An Address needs a default Address Template, which a site gets from its setup wizard.
	if not frappe.db.exists("Address Template", {"is_default": 1}):
		if frappe.db.exists("Address Template", "United States"):
			frappe.db.set_value("Address Template", "United States", "is_default", 1)
		else:
			frappe.get_doc(
				{
					"doctype": "Address Template",
					"country": "United States",
					"is_default": 1,
					"template": "{{ address_line1 }}<br>{{ city }}",
				}
			).insert()
	# Other apps can name suppliers by a field of their own and make more fields mandatory. The
	# test needs none of them, and it rolls the naming back.
	frappe.db.set_default("supp_master_name", "Supplier Name")
	supplier = frappe.get_doc({"doctype": "Supplier", "supplier_name": "_Test Check Payee"}).insert(
		ignore_mandatory=True
	)
	frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": "_Test Check Payee",
			"address_type": "Billing",
			"address_line1": "4120 Harbor Way",
			"city": "Tacoma",
			"state": "WA",
			"pincode": "98421",
			"country": "United States",
			"is_primary_address": 1,
			"links": [{"link_doctype": "Supplier", "link_name": supplier.name}],
		}
	).insert()
	return supplier.name
