import frappe

SETTINGS = "Evergro Portal Settings"
FIELD = "max_lawn_area"


def execute():
	"""Give saved settings the largest lawn area. A field with no saved row was never set."""
	if not frappe.db.sql("select 1 from tabSingles where doctype = %s limit 1", SETTINGS):
		return
	if frappe.db.sql("select 1 from tabSingles where doctype = %s and field = %s", (SETTINGS, FIELD)):
		return
	frappe.db.set_single_value(SETTINGS, FIELD, frappe.get_meta(SETTINGS).get_field(FIELD).default)
