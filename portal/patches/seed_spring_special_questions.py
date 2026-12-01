from frappe.utils.fixtures import sync_fixtures

from portal.services import offer_catalogue


def execute():
	"""The Spring special's questions and deal (spec 025). Safe to run twice: a campaign that has any keeps them."""
	# Fixtures sync after patches, so the Campaign's new fields are made here first
	sync_fixtures("portal")
	offer_catalogue.seed_spring_special()
