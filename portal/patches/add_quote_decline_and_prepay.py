import frappe
from frappe.utils import flt

from portal.services.quote_decline import REASON, REASONS

SETTINGS = "Evergro Portal Settings"
DEFAULTS = ("prepay_discount_percent", "prepay_discount_minimum")


def execute():
	"""The decline reasons of the quote page and the Pre-pay numbers (spec 050). A setting the migrate stored as 0
	counts as not set. Safe to run twice."""
	for reason in REASONS:
		if not frappe.db.exists(REASON, reason):
			frappe.get_doc({"doctype": REASON, "order_lost_reason": reason}).insert(ignore_permissions=True)
	for field in DEFAULTS:
		if not flt(frappe.db.get_single_value(SETTINGS, field)):
			default = flt(frappe.get_meta(SETTINGS).get_field(field).default)
			frappe.db.set_single_value(SETTINGS, field, default)
