# Copyright (c) 2026, UnifyXperts and contributors
# For license information, please see license.txt

"""The values that a check prints, from a Payment Entry or from a US Manual Check.

The print layout reads only these values, so both print alike. Every value is HTML-escaped here,
because the layout prints them as they are.
"""

import frappe
from frappe.utils import add_days, escape_html, flt, fmt_money, money_in_words, today

from us_check_printing.print_helpers import (
	amount_in_capitals,
	amount_in_figures,
	format_check_date,
	get_bank_line,
	get_currency_symbol,
	get_payee_address_lines,
	get_reference_dates,
	us_check_amount_in_words,
)

# Short names of the documents a check pays, as US accounting software prints them.
DOC_TYPE_LABELS = {
	"Purchase Invoice": "Bill",
	"Purchase Order": "Order",
	"Journal Entry": "Journal",
	"Sales Invoice": "Invoice",
}

# The formatdate formats of the template's Date Format options. System Format has none.
DATE_FORMATS = {"MM/DD/YYYY": "mm/dd/yyyy", "Month D, YYYY": "MMMM d, yyyy"}

WORD_FORMATS = ("System Format", "Dollars and xx/100", "Capitals and xx/100")
REFERENCE_SOURCES = ("Document Name", "Supplier Invoice No")
MEMO_SOURCES = ("Supplier Invoice Numbers", "Remarks")


def get_value_options(template) -> dict:
	"""Return the settings of a US Check Print Template that change the printed values.

	Each value comes from a fixed list, so the options are safe to write into the print's Jinja.
	"""
	return {
		"date_format": DATE_FORMATS.get(template.date_format, ""),
		"words": pick(template.amount_in_words_format, WORD_FORMATS),
		"currency_symbol": bool(template.show_currency_symbol),
		"protect": bool(template.protect_amount),
		"reference": pick(template.stub_reference, REFERENCE_SOURCES),
		"memo": pick(template.memo_source, MEMO_SOURCES),
	}


def us_check_values(doc, options: dict) -> frappe._dict:
	"""Return the values that the check Print Format prints for a Payment Entry. hooks.py adds it to Jinja."""
	return CheckValues(options).from_payment_entry(doc)


class CheckValues:
	"""Collects the printed values of one check."""

	def __init__(self, options: dict):
		self.options = options

	def make_sample(self) -> frappe._dict:
		"""Return made-up values, for the template preview."""
		return self.make_values(
			date=today(),
			check_number="8563",
			payee="Harbor Supply Co.",
			address_lines=["Harbor Supply Co.", "4120 Harbor Way", "Tacoma, WA 98421"],
			amount=2079.69,
			company=frappe.defaults.get_user_default("Company"),
			memo="INV89972",
			bank_line="1000 Business Checking (8338)",
			references=[
				{
					"date": add_days(today(), -30),
					"doc_type": "Bill",
					"reference": "INV89972",
					"supplied_by": "V00215",
					"original_amount": 2079.69,
					"balance_due": 2079.69,
					"payment": 2079.69,
				}
			],
		)

	def from_payment_entry(self, doc) -> frappe._dict:
		amount = doc.base_paid_amount or doc.base_received_amount
		address = get_payee_address_lines(doc.party_type, doc.party, doc.company)
		return self.make_values(
			date=doc.reference_date,
			check_number=doc.reference_no,
			payee=doc.party_name,
			address_lines=[doc.party_name, *address],
			amount=amount,
			company=doc.company,
			memo=self.get_payment_memo(doc),
			bank_line=get_bank_line(doc.paid_from, doc.bank_account),
			references=self.get_payment_references(doc),
		)

	def from_manual_check(self, doc) -> frappe._dict:
		address = (doc.payee_address or "").splitlines()
		return self.make_values(
			date=doc.check_date,
			check_number=doc.check_number,
			payee=doc.payee,
			address_lines=[doc.payee, *address],
			amount=doc.amount,
			company=doc.company,
			memo=doc.memo,
			bank_line=doc.bank_line,
			references=[
				{
					"date": row.date,
					"doc_type": row.doc_type,
					"reference": row.reference,
					"supplied_by": row.supplied_by,
					"original_amount": row.original_amount,
					"balance_due": row.balance_due,
					"payment": row.payment,
				}
				for row in doc.references
			],
		)

	def make_values(
		self, *, date, check_number, payee, address_lines, amount, company, memo, bank_line, references
	):
		amount = flt(amount)
		symbol = get_currency_symbol(company) if self.options.get("currency_symbol") else ""
		return frappe._dict(
			date=self.format_date(date),
			check_number=escape_html(check_number or ""),
			payee=escape_html(payee or ""),
			payee_address="<br>".join(escape_html(line) for line in address_lines if line),
			amount_in_words=escape_html(self.get_amount_in_words(amount, company)),
			amount_in_figures=escape_html(
				amount_in_figures(amount, symbol, self.options.get("protect", False))
			),
			check_amount=fmt_money(amount, precision=2),
			memo=escape_html(memo or ""),
			bank_line=escape_html(bank_line or ""),
			references=[self.format_reference(row) for row in references],
		)

	def get_amount_in_words(self, amount, company) -> str:
		words = self.options.get("words")
		if words == "Dollars and xx/100":
			return us_check_amount_in_words(amount)
		if words == "Capitals and xx/100":
			return amount_in_capitals(amount)
		currency = company and frappe.get_cached_value("Company", company, "default_currency")
		return money_in_words(amount, currency)

	def get_payment_memo(self, doc) -> str:
		if self.options.get("memo") == "Remarks":
			return doc.remarks
		return ", ".join(dict.fromkeys(row.bill_no for row in doc.references if row.bill_no))

	def get_payment_references(self, doc) -> list[dict]:
		dates = get_reference_dates(doc.references)
		by_invoice_number = self.options.get("reference") == "Supplier Invoice No"
		return [
			{
				"date": dates.get((row.reference_doctype, row.reference_name)),
				"doc_type": DOC_TYPE_LABELS.get(row.reference_doctype, row.reference_doctype),
				"reference": (by_invoice_number and row.bill_no) or row.reference_name,
				"supplied_by": doc.party,
				"original_amount": row.total_amount,
				"balance_due": row.outstanding_amount,
				"payment": row.allocated_amount,
			}
			for row in doc.references
		]

	def format_reference(self, row: dict) -> dict:
		return {
			"date": self.format_date(row.get("date")),
			"doc_type": escape_html(row.get("doc_type") or ""),
			"reference": escape_html(row.get("reference") or ""),
			"supplied_by": escape_html(row.get("supplied_by") or ""),
			"original_amount": format_amount(row.get("original_amount")),
			"balance_due": format_amount(row.get("balance_due")),
			"payment": format_amount(row.get("payment")),
		}

	def format_date(self, date) -> str:
		return format_check_date(date, self.options.get("date_format")) if date else ""


def format_amount(amount) -> str:
	return fmt_money(amount, precision=2) if amount is not None and amount != "" else ""


def pick(value: str | None, choices: tuple[str, ...]) -> str:
	return value if value in choices else choices[0]
