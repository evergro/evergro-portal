import frappe

EXPIRY_MINUTES = 15


def execute():
	"""Customers can log in with a link emailed to them, valid 15 minutes (spec 061, brief item 12). Safe to run twice."""
	frappe.db.set_single_value(
		"System Settings",
		{"login_with_email_link": 1, "login_with_email_link_expiry": EXPIRY_MINUTES},
	)
