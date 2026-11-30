import frappe

SETTINGS = "Evergro Portal Settings"
FIELD = "billing_day_change_interval_days"
OLD_DEFAULT = 30


def execute():
	"""No limit on changing the billing day for now. Only the old default is replaced, a value the owner chose stays."""
	# frappe.db.exists cannot look in tabSingles, so ask the table directly
	if not frappe.db.sql("select 1 from tabSingles where doctype = %s limit 1", SETTINGS):
		return
	if frappe.db.get_single_value(SETTINGS, FIELD) == OLD_DEFAULT:
		frappe.db.set_single_value(SETTINGS, FIELD, 0)
