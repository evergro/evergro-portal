import frappe
from frappe.utils import flt

SETTINGS = "Evergro Portal Settings"
FIELD = "annual_discount_percent"


def execute():
	"""Give the settings the 10% for paying a year upfront (spec 043). The migrate that adds the field can store 0 for
	it, so 0 counts as not set; any other value stays. Safe to run twice."""
	if flt(frappe.db.get_single_value(SETTINGS, FIELD)):
		return
	frappe.db.set_single_value(SETTINGS, FIELD, flt(frappe.get_meta(SETTINGS).get_field(FIELD).default))
