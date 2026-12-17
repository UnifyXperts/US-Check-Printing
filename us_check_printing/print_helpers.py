# Copyright (c) 2026, UnifyXperts and contributors
# For license information, please see license.txt

"""Functions that the check Print Formats call. hooks.py adds them to the Jinja of every print."""

import frappe
from frappe.utils import escape_html, flt, fmt_money
from num2words import num2words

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
	if show_currency_symbol:
		currency = frappe.get_cached_value("Company", doc.company, "default_currency")
		symbol = escape_html(frappe.get_cached_value("Currency", currency, "symbol") or "")

	if protect:
		return symbol + "*" * max(PROTECTED_AMOUNT_LENGTH - len(symbol) - len(number), 0) + number
	return f"{symbol} {number}".strip()
