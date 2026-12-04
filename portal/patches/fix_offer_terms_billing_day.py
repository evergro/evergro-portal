import frappe

from portal.services import offer_catalogue


def execute():
	"""Seeded terms said invoices are due on the 1st; billing days differ (spec 029 Decision 11). Only terms that are still
	exactly the seeded text change, and Premium's description only while it is the first seed's. Safe to run twice."""
	for seeded in (offer_catalogue.SEEDED_SPRING_TERMS, offer_catalogue.SEEDED_STANDARD_TERMS):
		new = seeded.strip()
		old = new.replace(offer_catalogue.DUE_SENTENCE, offer_catalogue.OLD_DUE_SENTENCE)
		for campaign in frappe.get_all("Campaign", filters={"custom_terms": old}, pluck="name"):
			frappe.db.set_value("Campaign", campaign, "custom_terms", new)
	if frappe.db.get_value("Item", "PKG-PREMIUM", "description") == offer_catalogue.OLD_PREMIUM_DESCRIPTION:
		frappe.db.set_value("Item", "PKG-PREMIUM", "description", offer_catalogue.PREMIUM_DESCRIPTION)
