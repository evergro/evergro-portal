import frappe

from portal.routing import get_dashboard_url
from portal.services import google_rating

no_cache = 1
# Listed in /sitemap.xml (spec 058)
sitemap = 1


def get_context(context):
	context.title = "Evergro Landscapers | Lawn care and landscaping in Heidelberg and Gauteng"
	context.description = "Professional lawn care and landscaping in Heidelberg and across Gauteng. Reliable recurring visits, clear updates and an easy customer portal. Get a free estimate."
	context.is_logged_in = frappe.session.user != "Guest"
	context.dashboard_url = get_dashboard_url(frappe.session.user) if context.is_logged_in else "/login"
	# From the cache only; empty until the daily job has a rating (spec 039)
	context.google_rating = google_rating.get_rating()
