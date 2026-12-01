import frappe

SETTINGS = "Evergro Portal Settings"


def execute():
	"""Give every setting that was never saved its default, once the settings have any saved value.

	A Single with no saved value reads every default. After one field is saved by code, the others read empty."""
	if not frappe.db.sql("select 1 from tabSingles where doctype = %s limit 1", SETTINGS):
		return
	saved = {row[0] for row in frappe.db.sql("select field from tabSingles where doctype = %s", SETTINGS)}
	for field in frappe.get_meta(SETTINGS).fields:
		if field.fieldname not in saved and field.default is not None and field.fieldtype != "Section Break":
			frappe.db.set_single_value(SETTINGS, field.fieldname, field.default)
