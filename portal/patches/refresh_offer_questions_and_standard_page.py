from frappe.utils.fixtures import sync_fixtures

from portal.services import offer_catalogue


def execute():
	"""The discovery questions, the standard page and its draft terms (spec 025). Safe to run twice: staff edits stay."""
	sync_fixtures("portal")
	offer_catalogue.seed_spring_special()
