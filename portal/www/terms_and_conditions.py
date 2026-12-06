from portal.website import policy

# Listed in /sitemap.xml (spec 058)
sitemap = 1


def get_context(context):
	context.title = "Terms and Conditions | Evergro Landscapers"
	context.description = "The terms for estimates, once-off jobs, maintenance plans, payments, late fees and the Pre-pay discount with Evergro Landscapers."
	context.policy = policy.get_policy_values()
