import frappe

SETTINGS = "Evergro Portal Settings"
FIELDS = ("referral_base_url", "referral_percent_per_friend", "referral_percent_cap")


def execute():
	"""Give saved settings the referral defaults. A field with no saved row was never set, so it takes the default."""
	if not frappe.db.sql("select 1 from tabSingles where doctype = %s limit 1", SETTINGS):
		return
	meta = frappe.get_meta(SETTINGS)
	for fieldname in FIELDS:
		saved = frappe.db.sql(
			"select 1 from tabSingles where doctype = %s and field = %s limit 1", (SETTINGS, fieldname)
		)
		if not saved:
			frappe.db.set_single_value(SETTINGS, fieldname, meta.get_field(fieldname).default)
