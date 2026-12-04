import frappe
from frappe.utils import flt

SETTINGS = "Evergro Portal Settings"
FIELD = "clean_up_percent_of_premium"


def execute():
	"""Give the settings the owner's 75% for the clean-up (spec 045). The migrate that adds the field can store 0 for it,
	so 0 counts as not set; any other value stays. Frappe runs a patch once. Safe to run twice."""
	if flt(frappe.db.get_single_value(SETTINGS, FIELD)):
		return
	frappe.db.set_single_value(SETTINGS, FIELD, flt(frappe.get_meta(SETTINGS).get_field(FIELD).default))
