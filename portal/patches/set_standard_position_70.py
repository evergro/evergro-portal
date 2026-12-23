import frappe

SETTINGS = "Evergro Portal Settings"
FIELD = "standard_price_position_percent"


def execute():
	"""Standard sits 70% of the way to Premium (owner, 2026-12-23; was 65). A percentage staff chose stays."""
	if frappe.db.get_single_value(SETTINGS, FIELD) in (None, 0, 65):
		frappe.db.set_single_value(SETTINGS, FIELD, 70)
