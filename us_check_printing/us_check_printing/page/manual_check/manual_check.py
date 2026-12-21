# Copyright (c) 2026, UnifyXperts and contributors
# For license information, please see license.txt

"""The Manual Check page: a check typed by hand, previewed and printed with a template's positions."""

import json

import frappe
from frappe import _

from us_check_printing.print_helpers import get_bank_line

CHECK_FIELDS = (
	"check_template",
	"bank_account",
	"bank_line",
	"check_number",
	"check_date",
	"amount",
	"payee",
	"payee_address",
	"memo",
)
REFERENCE_FIELDS = (
	"date",
	"doc_type",
	"reference",
	"supplied_by",
	"original_amount",
	"balance_due",
	"payment",
)


@frappe.whitelist(methods=["GET"])
def get_setup() -> dict:
	"""Return the check templates and the company bank accounts, with the bank line of each."""
	check_page_access()
	# The users of this page may have no access to Bank Account, so the page gets only these.
	bank_accounts = frappe.get_all(
		"Bank Account",
		filters={"is_company_account": 1, "disabled": 0},
		fields=["name", "account", "company"],
		order_by="name",
	)
	return {
		"templates": frappe.get_all("US Check Print Template", pluck="name", order_by="name"),
		"bank_accounts": [
			{"name": row.name, "company": row.company, "bank_line": get_bank_line(row.account, row.name)}
			for row in bank_accounts
		],
	}


@frappe.whitelist(methods=["POST"])
def preview_check(values: str) -> str:
	"""Return the HTML of the check as it would print. Nothing is saved."""
	check_page_access()
	doc = make_check(values)
	doc.set_bank_details()
	return doc.render_check()


@frappe.whitelist(methods=["POST"])
def print_check(values: str) -> dict:
	"""Save and submit the check, so it has a record, then return its HTML to print."""
	check_page_access()
	doc = make_check(values)
	doc.insert()
	doc.submit()
	return {"name": doc.name, "html": doc.render_check()}


def check_page_access():
	if not frappe.has_permission("US Manual Check", "create"):
		frappe.throw(
			_("You need the Manual Check User role to print manual checks."),
			frappe.PermissionError,
			title=_("Not Permitted"),
		)


def make_check(values: str):
	"""Return an unsaved US Manual Check with only the fields that the page sends."""
	values = json.loads(values)
	if not isinstance(values, dict):
		frappe.throw(_("The check values are not valid."), title=_("Invalid Check"))

	check = {field: values.get(field) for field in CHECK_FIELDS}
	references = [
		{field: row.get(field) for field in REFERENCE_FIELDS}
		for row in values.get("references") or []
		if isinstance(row, dict)
	]
	return frappe.get_doc({"doctype": "US Manual Check", **check, "references": references})
