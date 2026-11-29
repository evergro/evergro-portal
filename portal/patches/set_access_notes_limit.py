import frappe

SETTINGS = "Evergro Portal Settings"
FIELD = "max_access_notes_length"


def execute():
	"""Give saved settings the new limit's default. Settings never saved read every default already."""
	# frappe.db.exists cannot look in tabSingles, so ask the table directly
	if not frappe.db.sql("select 1 from tabSingles where doctype = %s limit 1", SETTINGS):
		return
	if frappe.db.get_single_value(SETTINGS, FIELD):
		return
	frappe.db.set_single_value(SETTINGS, FIELD, int(frappe.get_meta(SETTINGS).get_field(FIELD).default))
