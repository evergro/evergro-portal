from portal.website import policy


def get_context(context):
	context.title = "Terms and Conditions"
	context.description = "The terms for estimates, once-off jobs, maintenance plans, payments, late fees and the Pre-pay discount with Evergro Landscapers. Read them before you accept."
	context.policy = policy.get_policy_values()
