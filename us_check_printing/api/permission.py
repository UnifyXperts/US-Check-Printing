import frappe


def has_app_permission() -> bool:
	"""Show the app on the Apps screen only to users who can read the check templates."""
	return bool(frappe.has_permission("US Check Print Template", "read"))
