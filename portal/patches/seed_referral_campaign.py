from portal.services import referral_signup


def execute():
	"""The Refer a friend Campaign (spec 032), only when no Referral discount Campaign exists. Safe to run twice."""
	referral_signup.seed_referral_campaign()
