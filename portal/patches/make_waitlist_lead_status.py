from portal.services import offer_property


def execute():
	"""The Waitlist CRM Lead Status (spec 027). Only with CRM installed; safe to run twice."""
	offer_property.make_waitlist_status()
