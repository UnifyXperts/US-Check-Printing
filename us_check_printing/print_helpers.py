# Copyright (c) 2026, UnifyXperts and contributors
# For license information, please see license.txt

"""Formatters for the values that a check prints. They return plain text, not HTML."""

import frappe
from frappe.contacts.doctype.address.address import get_default_address
from frappe.utils import flt, fmt_money, formatdate
from num2words import num2words

# The date of a document the check pays. Orders have no posting date.
DATE_FIELDS = ("posting_date", "transaction_date")

# The amount in figures takes asterisks up to this many characters, so no digit fits before it.
PROTECTED_AMOUNT_LENGTH = 14


def us_check_amount_in_words(amount: float) -> str:
	"""Return the amount as a US check writes it, such as One Thousand Two Hundred Thirty-Seven and 05/100."""
	dollars, cents = split_amount(amount)
	words = get_dollar_words(dollars)
	words = " ".join("-".join(part.capitalize() for part in word.split("-")) for word in words.split())
	return f"{words} and {cents:02d}/100"


def amount_in_capitals(amount: float) -> str:
	"""Return the amount in capitals without hyphens, such as TWO THOUSAND SEVENTY NINE AND 69/100."""
	dollars, cents = split_amount(amount)
	return f"{get_dollar_words(dollars).replace('-', ' ').upper()} AND {cents:02d}/100"


def amount_in_figures(amount: float, currency_symbol: str = "", protect: bool = False) -> str:
	"""Return the amount in figures, with asterisks before it when protect is set."""
	number = fmt_money(amount, precision=2)
	if protect:
		fill = max(PROTECTED_AMOUNT_LENGTH - len(currency_symbol) - len(number), 0)
		return currency_symbol + "*" * fill + number
	return f"{currency_symbol} {number}".strip()


def get_currency_symbol(company: str | None) -> str:
	if not company:
		return ""
	currency = frappe.get_cached_value("Company", company, "default_currency")
	return frappe.get_cached_value("Currency", currency, "symbol") or "" if currency else ""


def get_payee_address_lines(party_type: str, party: str, company: str | None) -> list[str]:
	"""Return the lines of the payee's primary address, for a window envelope."""
	address_name = party_type and party and get_default_address(party_type, party)
	if not address_name:
		return []
	address = frappe.db.get_value(
		"Address",
		address_name,
		["address_line1", "address_line2", "city", "state", "pincode", "country"],
		as_dict=True,
	)
	lines = [address.address_line1, address.address_line2, get_city_line(address)]
	company_country = company and frappe.get_cached_value("Company", company, "country")
	if address.country and address.country != company_country:
		lines.append(address.country)
	return [line for line in lines if line]


def get_reference_dates(references) -> dict[tuple[str, str], str]:
	"""Return the date of each document the check pays, keyed by DocType and name.

	It reads one query per DocType, so a long stub costs no more than a short one.
	"""
	names_by_doctype: dict[str, list[str]] = {}
	for row in references:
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
			dates[(doctype, name)] = date
	return dates


def get_bank_line(account: str | None, bank_account: str | None) -> str:
	"""Return the bank line of the stub: the account number and name, and the last 4 digits of the bank account.

	Such as 1000 Arvest Business Checking (8338).
	"""
	parts = []
	if account:
		number, name = frappe.get_cached_value("Account", account, ["account_number", "account_name"])
		parts = [number, name]
	if bank_account:
		account_no, mask = frappe.get_cached_value("Bank Account", bank_account, ["bank_account_no", "mask"])
		if last_digits := (account_no or mask or "")[-4:]:
			parts.append(f"({last_digits})")
	return " ".join(part for part in parts if part)


def format_check_date(date, date_format: str | None) -> str:
	return formatdate(date, date_format) if date_format else formatdate(date)


def split_amount(amount: float) -> tuple[int, int]:
	return divmod(round(abs(flt(amount)) * 100), 100)


def get_dollar_words(dollars: int) -> str:
	return num2words(dollars, lang="en").replace(",", "").replace(" and ", " ")


def get_city_line(address) -> str:
	"""Return the US address line City, ST 12345."""
	line = address.city or ""
	if address.state:
		line = f"{line}, {address.state}" if line else address.state
	if address.pincode:
		line = f"{line} {address.pincode}".strip()
	return line
