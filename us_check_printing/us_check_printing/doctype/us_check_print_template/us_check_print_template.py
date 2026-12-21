# Copyright (c) 2026, UnifyXperts and contributors
# For license information, please see license.txt

import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from us_check_printing.check_values import CheckValues, get_value_options
from us_check_printing.us_check_printing.doctype.us_check_print_template.check_layout import (
	SIGNATURE_URL,
	CheckLayout,
	make_print_format_html,
)

CM_PER_INCH = 2.54


class USCheckPrintTemplate(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		amount_in_words_format: DF.Literal["System Format", "Dollars and xx/100", "Capitals and xx/100"]
		amt_in_figures_from_left_edge: DF.Float
		amt_in_figures_from_top_edge: DF.Float
		amt_in_word_width: DF.Float
		amt_in_words_from_left_edge: DF.Float
		amt_in_words_from_top_edge: DF.Float
		amt_in_words_line_spacing: DF.Float
		bank_name: DF.Data
		check_ref_dist_from_left_edge: DF.Float
		check_ref_dist_from_top_edge: DF.Float
		cheque_height: DF.Float
		cheque_size: DF.Literal["", "Regular", "A4", "Letter"]
		cheque_width: DF.Float
		date_dist_from_left_edge: DF.Float
		date_dist_from_top_edge: DF.Float
		date_format: DF.Literal["System Format", "MM/DD/YYYY", "Month D, YYYY"]
		font_family: DF.Literal["", "Arial", "Courier New", "Helvetica", "Times New Roman", "Verdana"]
		font_size: DF.Int
		has_print_format: DF.Check
		horizontal_offset: DF.Float
		memo_from_left_edge: DF.Float
		memo_from_top_edge: DF.Float
		memo_source: DF.Literal["Supplier Invoice Numbers", "Remarks"]
		memo_width: DF.Float
		payee_address_from_left_edge: DF.Float
		payee_address_from_top_edge: DF.Float
		payer_name_from_left_edge: DF.Float
		payer_name_from_top_edge: DF.Float
		print_check_number: DF.Check
		print_memo: DF.Check
		print_payee_address: DF.Check
		protect_amount: DF.Check
		scanned_cheque: DF.Attach | None
		show_currency_symbol: DF.Check
		signature: DF.AttachImage | None
		signature_from_left_edge: DF.Float
		signature_from_top_edge: DF.Float
		signature_width: DF.Float
		starting_position_from_top_edge: DF.Float
		stub_footer_from_top: DF.Float
		stub_reference: DF.Literal["Document Name", "Supplier Invoice No"]
		stubs: DF.Literal["Above and Below", "Above", "Below", "None"]
		table_1_distance_from_top_edge: DF.Float
		table_2_distance_from_top_edge: DF.Float
		unit: DF.Literal["Centimeters", "Inches"]
		vertical_offset: DF.Float
	# end: auto-generated types

	def validate(self):
		self.validate_signature()
		self.convert_distances()

	def convert_distances(self):
		"""Convert the distances when the unit changes outside the form, such as by Data Import.

		The form converts them as soon as the unit is picked, so they reach here changed. Only a
		new unit with every distance as it was saved is converted, so nothing converts twice.
		"""
		before = self.get_doc_before_save()
		if not before or not self.unit or self.unit == before.unit:
			return

		distances = [df.fieldname for df in self.meta.fields if df.fieldtype == "Float"]
		if any(flt(self.get(field)) != flt(before.get(field)) for field in distances):
			return

		factor, precision = (1 / CM_PER_INCH, 3) if self.unit == "Inches" else (CM_PER_INCH, 2)
		for field in distances:
			if self.get(field):
				self.set(field, flt(self.get(field) * factor, precision))

	def on_update(self):
		# A saved change reaches the print at once, so no one prints with old settings.
		if self.has_print_format:
			self.update_print_format()

	def update_print_format(self):
		print_format = get_print_format(self.name)
		print_format.html = make_print_format_html(self)
		# The HTML is built from this template's numbers and fixed text only. The user needs no
		# permission on Print Format for it.
		print_format.save(ignore_permissions=True)
		return print_format

	def validate_signature(self):
		"""The signature prints on checks, so keep it private and out of the print's Jinja."""
		if self.signature and not SIGNATURE_URL.fullmatch(self.signature):
			frappe.throw(
				_("Attach the signature as a private file. Its file name may hold no quotes, braces or %."),
				title=_("Signature Not Private"),
			)


@frappe.whitelist(methods=["POST"])
def create_or_update_cheque_print_format(template_name: str):
	if not frappe.has_permission("US Check Print Template", "write", doc=template_name):
		frappe.throw(
			_("You do not have permission to create or update a Print Format for {0}").format(template_name),
			frappe.PermissionError,
		)

	cheque_print = frappe.get_doc("US Check Print Template", template_name).update_print_format()
	frappe.db.set_value("US Check Print Template", template_name, "has_print_format", 1)
	return cheque_print


@frappe.whitelist(methods=["POST"])
def get_preview_html(template: str) -> str:
	"""Return the check as the template prints it, with sample values. It takes the unsaved form."""
	frappe.has_permission("US Check Print Template", "read", throw=True)
	values = json.loads(template)
	if not isinstance(values, dict):
		frappe.throw(_("The template values are not valid."), title=_("Invalid Template"))

	doc = frappe.get_doc({**values, "doctype": "US Check Print Template"})
	sample = CheckValues(get_value_options(doc)).make_sample()
	# The body holds only numbers and the app's own text, whatever the form sends. See CheckLayout.
	return frappe.render_template(CheckLayout(doc).make_body(), {"check": sample})  # nosemgrep


def get_print_format(name: str):
	"""Return the check Print Format of the template, or a new one.

	The Print Format has the template's name. Refuse a Print Format of that name that is not a
	check of this app, so that the update never overwrites it.
	"""
	if not frappe.db.exists("Print Format", name):
		return frappe.new_doc("Print Format").update(
			{
				"name": name,
				"doc_type": "Payment Entry",
				"standard": "No",
				"custom_format": 1,
				"print_format_type": "Jinja",
			}
		)

	print_format = frappe.get_doc("Print Format", name)
	if print_format.doc_type != "Payment Entry" or print_format.standard == "Yes":
		frappe.throw(
			_(
				"A Print Format named {0} exists already for {1}. Rename that Print Format, or make a new "
				"template with another Bank Name."
			).format(frappe.bold(name), frappe.bold(_(print_format.doc_type))),
			title=_("Print Format Name Taken"),
		)
	return print_format
