from portal.services import customer_defaults


def execute():
	"""The customer defaults production got by hand on 2026-12-05 (spec 046): Due on Receipt, Standard Selling, South
	Africa, fetch payment terms, the fortnightly uplift and the weed control rate. Only empty values are filled, and
	what a site lacks (no company yet) is skipped. Safe to run twice."""
	customer_defaults.fill_company_defaults()
	customer_defaults.fill_group_defaults()
	customer_defaults.fill_selling_and_accounts_defaults()
	customer_defaults.fill_portal_settings()
