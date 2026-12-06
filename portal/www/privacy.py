from portal.website import policy

# Listed in /sitemap.xml (spec 058)
sitemap = 1


def get_context(context):
	context.title = "Privacy Policy | Evergro Landscapers"
	context.description = "What personal information Evergro Landscapers collects, why, who sees it, how long we keep it and how to use your rights under POPIA."
	context.policy = policy.get_policy_values()
