from portal.services import offer_subscription


def execute():
	"""The Subscription Plans of the offer, priced from the price list (spec 028 Decision 9). Safe to run twice."""
	offer_subscription.seed_plans()
