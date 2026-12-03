import frappe

from portal.services import offer_catalogue

SETTINGS = "Evergro Portal Settings"
OLD_MINIMUM = 250
OLD_TERMS, NEW_TERMS = "The minimum call-out is R250 a visit.", "The minimum call-out is R100 a visit."


def execute():
	"""The owner's R100 call-out (spec 041). Only a minimum still at the old seeded R250 and the seeded terms sentence
	change, so a value staff set stays. Safe twice."""
	for field in ("weekly_minimum_per_visit", "fortnightly_minimum_per_visit"):
		if frappe.db.get_single_value(SETTINGS, field) == OLD_MINIMUM:
			frappe.db.set_single_value(SETTINGS, field, offer_catalogue.CALL_OUT_MINIMUM)
	for name, terms in frappe.get_all(
		"Campaign",
		filters={"custom_terms": ["like", f"%{OLD_TERMS}%"]},
		fields=["name", "custom_terms"],
		as_list=True,
	):
		frappe.db.set_value("Campaign", name, "custom_terms", terms.replace(OLD_TERMS, NEW_TERMS))
