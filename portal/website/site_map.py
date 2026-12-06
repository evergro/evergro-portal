"""The human site map at `/site-map` (spec 059): the same addresses as sitemap.xml, grouped and named for a reader."""

from portal.website import blog, crawlers

POSTS_SHOWN = 50
MAIN_ROUTES = ("", "services", "about", "projects", "contact")
LEGAL_ROUTES = ("privacy", "terms-and-conditions", "login", "site-map")


def get_groups() -> list[dict]:
	pages = {entry["route"]: entry for entry in crawlers.get_static_entries()}
	offers = crawlers.get_offer_entries()
	groups = [
		{"title": "Our website", "entries": [to_link(pages[route]["label"], route) for route in MAIN_ROUTES]},
		{"title": "Blog", "entries": get_blog_links()},
		{"title": "Offers", "entries": [to_link(offer["label"], offer["route"]) for offer in offers]},
		{
			"title": "Customers and legal",
			"entries": [to_link(pages[route]["label"], route) for route in LEGAL_ROUTES],
		},
	]
	return [group for group in groups if group["entries"]]


def to_link(label: str, route: str) -> dict:
	return {"label": label, "url": "/" + route}


def get_blog_links() -> list[dict]:
	links = [to_link("All blog posts", blog.BLOG_ROUTE)]
	links += [to_link(category["title"], category["route"]) for category in blog.get_categories()]
	posts = blog.get_latest_posts(POSTS_SHOWN, "")
	return links + [to_link(post.title, post.route) for post in posts]
