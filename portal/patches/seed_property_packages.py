from portal.services import package_option_seed


def execute():
	"""The business packages, priced by hand only (spec 070 Phase 7). Safe to run twice."""
	package_option_seed.seed_property_packages()
