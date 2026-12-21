from us_check_printing.install import add_to_accounting_sidebar


def execute():
	# A link already in the sidebar is kept, so only the Manual Check page is added.
	add_to_accounting_sidebar()
