import frappe

from portal.services import offer_catalogue, referral_signup


def execute():
	"""The owner's approved clauses of 2026-12-04 (spec 045), on Campaigns whose terms are still exactly a seeded text.
	Terms staff edited stay as they are. Safe to run twice: the new text is no longer a seeded old one."""
	seeded = {
		offer_catalogue.SEEDED_SPRING_TERMS.strip(): offer_catalogue.SPRING_TERMS,
		offer_catalogue.SEEDED_STANDARD_TERMS.strip(): offer_catalogue.STANDARD_TERMS,
		referral_signup.get_referral_terms(is_seeded_text=True): referral_signup.get_referral_terms(),
	}
	for name, terms in frappe.get_all("Campaign", fields=["name", "custom_terms"], as_list=True):
		new = seeded.get((terms or "").strip())
		if new:
			frappe.db.set_value("Campaign", name, "custom_terms", new)
