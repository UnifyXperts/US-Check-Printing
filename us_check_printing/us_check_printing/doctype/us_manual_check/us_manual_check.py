# Copyright (c) 2026, UnifyXperts and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from us_check_printing.check_values import CheckValues, get_value_options
from us_check_printing.print_helpers import get_bank_line
from us_check_printing.us_check_printing.doctype.us_check_print_template.check_layout import (
	PAGE_STYLE,
	CheckLayout,
)


class USManualCheck(Document):
	def validate(self):
		self.set_bank_details()
		if flt(self.amount) <= 0:
			frappe.throw(_("Enter an Amount greater than 0."), title=_("Check Amount Missing"))

	def before_submit(self):
		self.validate_check_number_unused()

	def set_bank_details(self):
		if self.bank_account:
			account, company = frappe.db.get_value("Bank Account", self.bank_account, ["account", "company"])
			self.company = company or self.company
			self.bank_line = self.bank_line or get_bank_line(account, self.bank_account)
		self.company = self.company or get_default_company()
		if self.company:
			self.currency = frappe.get_cached_value("Company", self.company, "default_currency")

	def validate_check_number_unused(self):
		"""A check number prints once for one account, so a second check with it is a mistake."""
		filters = {"check_number": self.check_number, "docstatus": 1, "name": ["!=", self.name]}
		if self.bank_account:
			filters["bank_account"] = self.bank_account
		else:
			filters["check_template"] = self.check_template
		used_by = frappe.db.get_value("US Manual Check", filters)
		if not used_by and self.bank_account:
			used_by = frappe.db.get_value(
				"Payment Entry",
				{"docstatus": 1, "bank_account": self.bank_account, "reference_no": self.check_number},
			)
		if used_by:
			frappe.throw(
				_(
					"Check number {0} is already printed on {1}. Enter the number of the next blank check."
				).format(frappe.bold(self.check_number), frappe.bold(used_by)),
				title=_("Check Number Used"),
			)

	def render_check(self) -> str:
		"""Return the HTML of the check, printed with the positions of its template."""
		template = frappe.get_doc("US Check Print Template", self.check_template)
		values = CheckValues(get_value_options(template)).from_manual_check(self)
		# The body holds only numbers and the app's own text. See CheckLayout.
		body = CheckLayout(template).make_body()
		return PAGE_STYLE + frappe.render_template(body, {"check": values})  # nosemgrep


def get_default_company() -> str | None:
	"""Return the user's default company, else the site's, else the only company."""
	company = frappe.defaults.get_user_default("Company") or frappe.defaults.get_global_default("company")
	if company:
		return company
	companies = frappe.get_all("Company", pluck="name", limit=2)
	return companies[0] if len(companies) == 1 else None


@frappe.whitelist(methods=["GET"])
def get_check_html(name: str) -> str:
	"""Return the HTML of a submitted manual check, to print it again."""
	doc = frappe.get_doc("US Manual Check", name)
	doc.check_permission("print")
	return doc.render_check()
