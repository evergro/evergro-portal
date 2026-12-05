from portal.services import public_holidays


def execute():
	"""South Africa's public holidays of 2026 and 2027 on the default Company's Holiday List, only the dates it lacks
	(spec 048 Decision 9). Safe to run twice."""
	public_holidays.seed()
