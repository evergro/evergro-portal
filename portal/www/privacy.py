from portal.website import policy


def get_context(context):
	context.title = "Privacy Policy"
	context.description = "What personal information Evergro Landscapers collects, why, who sees it, how long we keep it and how to use your POPIA rights. Contact our Information Officer."
	context.policy = policy.get_policy_values()
