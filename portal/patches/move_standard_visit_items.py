from portal.services import offer_catalogue


def execute():
	"""The standard visit items into Maintenance Services for the referral discount (spec 032). Safe to run twice."""
	offer_catalogue.move_standard_visit_items()
