# Copyright (c) 2026, UnifyXperts and contributors
# For license information, please see license.txt

"""Functions that the check Print Formats call. hooks.py adds them to the Jinja of every print."""

import frappe
from frappe.contacts.doctype.address.address import get_default_address
from frappe.utils import escape_html, flt, fmt_money, formatdate
from num2words import num2words

# The date of a document the check pays. Orders have no posting date.
DATE_FIELDS = ("posting_date", "transaction_date")

# The amount in figures takes asterisks up to this many characters, so no digit fits before it.
PROTECTED_AMOUNT_LENGTH = 14


def us_check_amount_in_words(amount: float) -> str:
	"""Return the amount as a US check writes it, such as One Thousand Two Hundred Thirty-Seven and 05/100."""
	dollars, cents = divmod(round(abs(flt(amount)) * 100), 100)
	words = num2words(dollars, lang="en").replace(",", "").replace(" and ", " ")
	words = " ".join("-".join(part.capitalize() for part in word.split("-")) for word in words.split())
	return f"{words} and {cents:02d}/100"


def us_check_amount_in_figures(doc, show_currency_symbol: bool = True, protect: bool = False) -> str:
	"""Return the check amount in figures, with asterisks before it when protect is set."""
	number = fmt_money(doc.base_paid_amount or doc.base_received_amount, precision=2)
	symbol = ""
	if show_currency_symbol and doc.company:
		currency = frappe.get_cached_value("Company", doc.company, "default_currency")
		symbol = escape_html(frappe.get_cached_value("Currency", currency, "symbol") or "")

	if protect:
		return symbol + "*" * max(PROTECTED_AMOUNT_LENGTH - len(symbol) - len(number), 0) + number
	return f"{symbol} {number}".strip()


def us_check_payee_address(doc) -> str:
	"""Return the payee name and primary address as HTML lines, for a window envelope."""
	lines = [doc.party_name]
	if address_name := get_default_address(doc.party_type, doc.party):
		address = frappe.db.get_value(
			"Address",
			address_name,
			["address_line1", "address_line2", "city", "state", "pincode", "country"],
			as_dict=True,
		)
		lines += [address.address_line1, address.address_line2, get_city_line(address)]
		company_country = doc.company and frappe.get_cached_value("Company", doc.company, "country")
		if address.country and address.country != company_country:
			lines.append(address.country)
	return "<br>".join(escape_html(line) for line in lines if line)


def us_check_reference_dates(doc) -> dict[tuple[str, str], str]:
	"""Return the date of each document the check pays, keyed by DocType and name.

	It reads one query per DocType, so a long stub costs no more than a short one.
	"""
	names_by_doctype: dict[str, list[str]] = {}
	for row in doc.references:
		names_by_doctype.setdefault(row.reference_doctype, []).append(row.reference_name)

	dates = {}
	for doctype, names in names_by_doctype.items():
		meta = frappe.get_meta(doctype)
		date_field = next((field for field in DATE_FIELDS if meta.has_field(field)), None)
		if not date_field:
			continue
		rows = frappe.get_all(
			doctype, filters={"name": ["in", names]}, fields=["name", date_field], as_list=True
		)
		for name, date in rows:
			dates[(doctype, name)] = formatdate(date)
	return dates


def us_check_memo(doc, source: str) -> str:
	"""Return the memo line: the supplier invoice numbers the check pays, or the payment remarks."""
	if source == "Remarks":
		return escape_html(doc.remarks or "")
	invoice_numbers = dict.fromkeys(row.bill_no for row in doc.references if row.bill_no)
	return escape_html(", ".join(invoice_numbers))


def get_city_line(address) -> str:
	"""Return the US address line City, ST 12345."""
	line = address.city or ""
	if address.state:
		line = f"{line}, {address.state}" if line else address.state
	if address.pincode:
		line = f"{line} {address.pincode}".strip()
	return line
