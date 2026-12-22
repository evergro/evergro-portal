import frappe

SETTING = "disable_standard_email_footer"


def execute():
	"""No "Sent via ERPNext" under an email: the standard System Settings switch. Safe to run twice."""
	frappe.db.set_single_value("System Settings", SETTING, 1)
	# Frappe reads this switch from the defaults, which only a save of System Settings would fill
	frappe.db.set_default(SETTING, 1)
