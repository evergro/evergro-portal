import frappe
from frappe.utils import cint

SECONDS_IN_SEVEN_DAYS = 7 * 24 * 60 * 60


def execute():
	"""Portal invites carry a set-password link that lasts 7 days (spec 017, Decision 15). Never shortens a longer setting."""
	current = frappe.db.get_single_value("System Settings", "reset_password_link_expiry_duration")
	if cint(current) < SECONDS_IN_SEVEN_DAYS:
		frappe.db.set_single_value(
			"System Settings", "reset_password_link_expiry_duration", SECONDS_IN_SEVEN_DAYS
		)
