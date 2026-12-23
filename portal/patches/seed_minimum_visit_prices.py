from frappe.utils.fixtures import sync_fixtures

from portal.services import minimum_visit_seed


def execute():
	"""The two minimum visit charges become Items with a dated price (spec 070 Phase 6). Safe to run twice."""
	# Fixtures sync after patches, and saving an Item Price reads its Property field
	sync_fixtures("portal")
	minimum_visit_seed.seed()
