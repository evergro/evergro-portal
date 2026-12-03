import frappe

SETTINGS = "Evergro Portal Settings"
FIELDS = ("skip_cut_off_hours", "reschedule_cut_off_hours", "reschedule_window_days")


def execute():
	"""Give saved settings the skip and reschedule defaults (spec 042). A value already stored stays."""
	# Settings never saved read every default already
	if not frappe.db.sql("select 1 from tabSingles where doctype = %s limit 1", SETTINGS):
		return
	meta = frappe.get_meta(SETTINGS)
	for field in FIELDS:
		stored = frappe.db.sql(
			"select 1 from tabSingles where doctype = %s and field = %s limit 1", (SETTINGS, field)
		)
		if not stored:
			frappe.db.set_single_value(SETTINGS, field, int(meta.get_field(field).default))
