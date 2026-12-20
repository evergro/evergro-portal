import frappe

from portal.patches.remove_records import delete_records, delete_settings

ITEM = "SVC-VISIT-CREDIT"


def execute():
	"""The automatic visit credit is gone: staff credit by hand with a Credit Note (spec 061, 2026-12-18)."""
	delete_records("Notification", ["Visit Credit"])
	delete_records("Notification Type", ["Visit Credit"])
	delete_settings(["visit_credit_rounding", "visit_credit_look_back_days"])
	if not frappe.db.exists("Sales Invoice Item", {"item_code": ITEM}):
		delete_records("Item", [ITEM])
