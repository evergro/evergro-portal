from portal.services import offer_subscription


def execute():
	# A yearly twin of each monthly offer plan, for a plan paid a year upfront (spec 043). Safe to run twice
	offer_subscription.seed_yearly_plans()
