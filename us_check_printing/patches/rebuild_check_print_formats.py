import frappe


def execute():
	"""Rebuild every check Print Format, so it prints the new stub and reads the values the new way.

	The old Print Formats call print functions that the app no longer has.
	"""
	for name in frappe.get_all("US Check Print Template", filters={"has_print_format": 1}, pluck="name"):
		frappe.get_doc("US Check Print Template", name).update_print_format()
