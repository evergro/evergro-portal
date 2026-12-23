from portal.services import minimum_visit_seed


def execute():
	"""The two minimum visit charges become Items with a dated price (spec 070 Phase 6). Safe to run twice."""
	minimum_visit_seed.seed()
