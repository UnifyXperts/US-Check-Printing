# Copyright (c) 2026, UnifyXperts and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from us_check_printing.print_helpers import (
	us_check_amount_in_figures,
	us_check_amount_in_words,
	us_check_memo,
	us_check_payee_address,
	us_check_reference_dates,
)
from us_check_printing.us_check_printing.doctype.us_check_print_template.check_layout import (
	make_print_format_html,
)


class TestCheckLayout(IntegrationTestCase):
	def test_defaults_print_as_before(self):
		html = make_print_format_html(make_template())

		self.assertIn("frappe.utils.money_in_words(doc.base_paid_amount", html)
		self.assertIn('doc.get_formatted("base_paid_amount")', html)
		self.assertIn("frappe.utils.formatdate(doc.reference_date)", html)
		self.assertIn("left:0cm; top:0cm;", html)
		self.assertEqual(html.count("<thead>"), 2)
		self.assertIn('row.get_formatted("allocated_amount", doc) }}</td>\n\t\t\t\t<td', html)
		for part in ("us_check_payee_address", "us_check_memo", "<img", "font-family"):
			self.assertNotIn(part, html)

	def test_inches_and_offsets(self):
		html = make_print_format_html(
			make_template(unit="Inches", horizontal_offset=0.1, vertical_offset=-0.05, cheque_width=8.5)
		)

		self.assertIn("left:0.1in; top:-0.05in;", html)
		self.assertIn("width:8.5in;", html)
		self.assertNotIn("8.5cm", html)

	def test_text_settings(self):
		html = make_print_format_html(
			make_template(font_family="Courier New", font_size=11, date_format="MM/DD/YYYY")
		)

		self.assertIn("font-family:'Courier New', monospace; font-size:11pt;", html)
		self.assertIn('frappe.utils.formatdate(doc.reference_date, "mm/dd/yyyy")', html)

	def test_amount_settings(self):
		html = make_print_format_html(
			make_template(
				amount_in_words_format="Dollars and xx/100", protect_amount=1, show_currency_symbol=0
			)
		)

		self.assertIn("us_check_amount_in_words(doc.base_paid_amount", html)
		self.assertIn("us_check_amount_in_figures(doc, False, True)", html)
		self.assertIn("*" * 200, html)

	def test_optional_parts(self):
		html = make_print_format_html(
			make_template(
				print_payee_address=1, print_memo=1, memo_source="Remarks", signature="/private/files/sig.png"
			)
		)

		self.assertIn("us_check_payee_address(doc)", html)
		self.assertIn('us_check_memo(doc, "Remarks")', html)
		self.assertIn('<img src="/private/files/sig.png"', html)

	def test_stub_settings(self):
		html = make_print_format_html(
			make_template(stubs="Below", stub_reference="Supplier Invoice No", stub_shows_invoice_total=1)
		)

		self.assertEqual(html.count("<thead>"), 1)
		self.assertLess(html.index("{{ frappe.utils.money_in_words"), html.index("<thead>"))
		self.assertIn("(row.bill_no or row.reference_name", html)
		self.assertIn('row.get_formatted("total_amount", doc)', html)

		self.assertNotIn("<thead>", make_print_format_html(make_template(stubs="None")))

	def test_signature_must_be_private(self):
		for url in ("/files/sig.png", '/private/files/a".png', "/private/files/{{x}}.png"):
			template = make_template(bank_name="_Test Bank For Check Signature", signature=url)
			self.assertRaises(frappe.ValidationError, template.insert)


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

	def test_amount_in_figures(self):
		payment = frappe.new_doc("Payment Entry")
		payment.update({"company": None, "base_paid_amount": 1237.05})

		self.assertEqual(us_check_amount_in_figures(payment, False, False), "1,237.05")
		protected = us_check_amount_in_figures(payment, False, True)
		self.assertEqual(protected, "******1,237.05")

	def test_payee_address(self):
		supplier = make_supplier()
		payment = frappe.new_doc("Payment Entry")
		# Without a company the country prints, as for a payee abroad.
		payment.update(
			{
				"company": None,
				"party_type": "Supplier",
				"party": supplier,
				"party_name": "<b>Cascade & Co</b>",
			}
		)

		self.assertEqual(
			us_check_payee_address(payment),
			"&lt;b&gt;Cascade &amp; Co&lt;/b&gt;<br>4120 Harbor Way<br>Tacoma, WA 98421<br>United States",
		)

	def test_memo(self):
		payment = frappe.new_doc("Payment Entry")
		payment.remarks = "Paid <in full>"
		for bill_no in ("INV-1", "INV-1", "<i>INV-2</i>", None):
			payment.append("references", {"reference_doctype": "Purchase Invoice", "bill_no": bill_no})

		self.assertEqual(
			us_check_memo(payment, "Supplier Invoice Numbers"), "INV-1, &lt;i&gt;INV-2&lt;/i&gt;"
		)
		self.assertEqual(us_check_memo(payment, "Remarks"), "Paid &lt;in full&gt;")


class TestReferenceDates(IntegrationTestCase):
	def test_reads_orders_and_skips_what_it_cannot_date(self):
		payment = frappe.new_doc("Payment Entry")
		payment.append(
			"references", {"reference_doctype": "Purchase Order", "reference_name": "_Test PO None"}
		)
		payment.append("references", {"reference_doctype": "ToDo", "reference_name": "_Test ToDo None"})

		self.assertEqual(us_check_reference_dates(payment), {})


def make_template(bank_name="_Test Bank For Check Layout", **values):
	template = frappe.new_doc("US Check Print Template")
	template.update({"bank_name": bank_name, "cheque_size": "Regular", **values})
	return template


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
	supplier = frappe.get_doc({"doctype": "Supplier", "supplier_name": "_Test Check Payee"}).insert()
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
