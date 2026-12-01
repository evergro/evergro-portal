from frappe.utils.fixtures import sync_fixtures

from portal.patches import fill_portal_settings_defaults
from portal.services import offer_catalogue


def execute():
	"""Items, packages and sliced rates from the business notes (spec 025). Safe to run twice."""
	# Fixtures sync after patches, so a new site has no Campaign fields yet: make them first
	sync_fixtures("portal")
	offer_catalogue.seed()
	fill_portal_settings_defaults.execute()
