from frappe.utils.fixtures import sync_fixtures

from portal.services import offer_catalogue


def execute():
	"""Draft terms for the Spring special (spec 025, for lawyer review). Safe to run twice: existing terms are kept."""
	sync_fixtures("portal")
	offer_catalogue.seed_terms(offer_catalogue.SPRING_NAME)
