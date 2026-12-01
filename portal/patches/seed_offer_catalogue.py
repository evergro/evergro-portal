import frappe

from portal.patches import fill_portal_settings_defaults
from portal.services import offer_catalogue


def execute():
	"""Items, packages and sliced rates from the business notes (spec 025). Safe to run twice."""
	offer_catalogue.seed()
	fill_portal_settings_defaults.execute()
