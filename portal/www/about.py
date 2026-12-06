from portal.services import google_rating


def get_context(context):
	context.title = "About Evergro Landscapers | Over a decade of garden care in Gauteng"
	context.description = "Evergro Landscapers has cared for lawns and gardens across Gauteng for over a decade, from Heidelberg and Nigel to Katlehong and Alberton. Meet the team and our promise."
	# From the cache only, like the landing page (spec 039)
	context.google_rating = google_rating.get_rating()
	context.no_cache = 1


# Listed in /sitemap.xml (spec 058)
sitemap = 1
