from portal.services.staff_signature import fill_missing_signatures


def execute():
	"""Every staff member gets the signature. One that has content is kept, so it is safe to run twice."""
	fill_missing_signatures()
