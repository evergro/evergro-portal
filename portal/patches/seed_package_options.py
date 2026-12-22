from portal.services import package_option_seed


def execute():
	"""The six Items sold, their plans and the option table (spec 070). Safe to run twice."""
	package_option_seed.seed()
