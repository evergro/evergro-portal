from portal.website import site_map

no_cache = 1


def get_context(context):
	context.title = "Site Map"
	context.description = "Every page on the Evergro Landscapers website in one list: services, projects, blog, offers, contact details and legal pages. Lawn care in Gauteng."
	context.groups = site_map.get_groups()
