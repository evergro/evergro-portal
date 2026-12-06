from portal.services import google_rating


def get_context(context):
	context.title = "About Our Garden Care Team in Gauteng"
	context.description = "Evergro Landscapers has cared for lawns and gardens across Gauteng for over a decade, from Heidelberg to Katlehong. Meet the team and our promise to you."
	# From the cache only, like the landing page (spec 039)
	context.google_rating = google_rating.get_rating()
	context.no_cache = 1
