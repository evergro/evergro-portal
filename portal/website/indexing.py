"""Which addresses search engines may list (spec 059). One table, so there is one place to read and to change.

Everything public ranks. Only employee pages and private customer pages are noindex. They are not blocked in
`robots.txt`: a crawler that may not fetch a page can never read its noindex, and could still list the bare address."""

import re

import frappe

INDEX = True
NOINDEX = False

# The first rule that matches wins, so a narrow rule goes above the wide one it is a part of
RULES = (
	# The public offer landing page ranks; its steps (questions, measuring, price, sign-up) are for the person in the flow
	(r"^/offer/[^/]+$", INDEX, "An offer's landing page is a marketing page"),
	(r"^/offer(/.*)?$", NOINDEX, "The steps of an offer flow"),
	(r"^/refer(/.*)?$", NOINDEX, "A friend's referral link only redirects to an offer"),
	(r"^/start(/.*)?$", NOINDEX, "The old address of the offer flow"),
	(r"^/promo(/.*)?$", NOINDEX, "The old address of the offers"),
	# Employee pages
	(r"^/(app|desk|crm|crm-form|raven|wiki-app|api)(/.*)?$", NOINDEX, "Staff tools and the API"),
	(
		r"^/(printview|list|message|third_party_apps|complete-signup|confirm-workflow-action)(/.*)?$",
		NOINDEX,
		"Desk",
	),
	# Private customer pages
	(r"^/(portal|quote|me|profile|update-password|update-profile)(/.*)?$", NOINDEX, "A customer's own pages"),
	(r"^/(pay|paystack-checkout|my-payments|orders|invoices)(/.*)?$", NOINDEX, "Payments and documents"),
	(r"^/private(/.*)?$", NOINDEX, "Private files"),
	# ERPNext web shop pages this site does not use
	(
		r"^/(all-products|shop-by-category|book-appointment|book_appointment|lms|support)(/.*)?$",
		NOINDEX,
		"Unused",
	),
)
COMPILED_RULES = tuple((re.compile(pattern), is_indexed) for pattern, is_indexed, _reason in RULES)

# Each public page with its name and the day its text last changed, for the sitemap and the site map page. Change the
# date in the same commit as the text, as POLICY_LAST_UPDATED does: file times on a built image are all the build day.
# The home page is first. `/blog` is dated from its newest post, offers from their Campaign.
PAGES = (
	("", "Home", "2026-12-06"),
	("services", "Services", "2026-12-06"),
	("about", "About us", "2026-12-06"),
	("projects", "Projects", "2026-12-06"),
	("contact", "Contact", "2026-12-06"),
	("privacy", "Privacy policy", "2026-12-06"),
	("terms-and-conditions", "Terms and conditions", "2026-12-06"),
	("login", "Customer login", "2026-12-06"),
	("site-map", "Site map", "2026-12-06"),
)


def normalise(path: str) -> str:
	return "/" + path.split("?")[0].split("#")[0].strip("/")


def get_wiki_routes() -> list[str]:
	"""A Wiki Space is at its own address, `/docs` and `/evergro`. They are the team's notes, not for search."""
	if not frappe.db.table_exists("Wiki Space"):
		return []
	return [route.strip("/") for route in frappe.get_all("Wiki Space", pluck="route") if route]


def is_indexable(path: str) -> bool:
	path = normalise(path)
	for pattern, is_indexed in COMPILED_RULES:
		if pattern.match(path):
			return is_indexed
	first_part = path.strip("/").split("/")[0]
	return first_part not in get_wiki_routes()
