"""`/sitemap.xml`, `/robots.txt` and the blog feed `/rss.xml` for the public website (spec 058).

Frappe's own sitemap lists only pages with a fixed template and the lastmod of every page is today, so it misses the blog
list and tells a crawler that nothing is older than today. These two renderers list the website's pages and the
published blog, and take the host from the site's `host_name`, so the cutover is one setting."""

from datetime import timezone
from email.utils import format_datetime
from xml.sax.saxutils import escape

import frappe
from frappe.utils import get_url
from frappe.website.page_renderers.base_renderer import BaseRenderer
from werkzeug.wrappers import Response

from portal.services import offers
from portal.website import indexing, seo

SITEMAP_PATH = "sitemap.xml"
ROBOTS_PATH = "robots.txt"
FEED_PATH = "rss.xml"
FEED_LENGTH = 20


def get_static_entries() -> list[dict]:
	return [
		{"route": route, "label": label, "modified": modified} for route, label, modified in indexing.PAGES
	]


def get_offer_entries() -> list[dict]:
	"""The offers that rank: running, for new customers and not a referral (its text is written for a friend)."""
	entries = []
	campaigns = frappe.get_all(
		"Campaign",
		filters={"custom_slug": ["is", "set"]},
		fields=["name", "custom_slug", "custom_reward_type", "modified"],
		order_by="modified desc",
	)
	standard = offers.find_campaign_name(offers.STANDARD_SLUG)
	for campaign in campaigns:
		slug = offers.STANDARD_SLUG if campaign.name == standard else campaign.custom_slug
		offer = offers.get_offer(slug)
		if (
			not offer["isActive"]
			or offer.get("isMembersOnly")
			or campaign.custom_reward_type == offers.REFERRAL_DISCOUNT
		):
			continue
		entries.append(
			{
				"route": f"offer/{slug}",
				"label": offer["headline"],
				"modified": f"{campaign.modified:%Y-%m-%d}",
			}
		)
	return entries


def get_blog_rows() -> list[dict]:
	"""The blog list, the categories that hold a published post and every published post, with when each changed."""
	posts = frappe.get_all(
		"Blog Post",
		filters={"published": 1},
		fields=["route", "modified", "blog_category"],
		order_by="published_on desc, creation desc",
	)
	if not posts:
		return []
	rows = [{"route": "blog", "modified": max(post.modified for post in posts)}]
	for category in {post.blog_category for post in posts}:
		route = frappe.db.get_value("Blog Category", {"name": category, "published": 1}, "route")
		modified = max(post.modified for post in posts if post.blog_category == category)
		rows += [{"route": route, "modified": modified}] if route else []
	return [*rows, *({"route": post.route, "modified": post.modified} for post in posts)]


def get_blog_entries() -> list[dict]:
	return [{"route": row["route"], "modified": f"{row['modified']:%Y-%m-%d}"} for row in get_blog_rows()]


def get_sitemap_entries() -> list[dict]:
	"""Every address that may rank, with when it changed. The one list behind sitemap.xml and the site map page."""
	return [*get_static_entries(), *get_blog_entries(), *get_offer_entries()]


def get_sitemap_xml() -> str:
	urls = [
		f"<url><loc>{escape(get_url('/' + entry['route'] if entry['route'] else '/'))}</loc>"
		f"<lastmod>{entry['modified']}</lastmod></url>"
		for entry in get_sitemap_entries()
	]
	return (
		'<?xml version="1.0" encoding="UTF-8"?>\n'
		'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"
	)


def get_robots_txt() -> str:
	rules = (frappe.db.get_single_value("Website Settings", "robots_txt") or "").strip()
	return (
		f"{rules}\n\nSitemap: {get_url('/' + SITEMAP_PATH)}\n"
		if rules
		else f"Sitemap: {get_url('/' + SITEMAP_PATH)}\n"
	)


def get_feed_xml() -> str:
	"""RSS 2.0 with the dates RSS asks for (Frappe's own feed writes plain dates that readers reject)."""
	settings = frappe.get_cached_doc("Blog Settings")
	posts = frappe.get_all(
		"Blog Post",
		filters={"published": 1},
		fields=["title", "route", "blog_intro", "published_on", "modified"],
		order_by="published_on desc, creation desc",
		page_length=FEED_LENGTH,
	)
	items = "".join(
		f"<item><title>{escape(post.title)}</title><link>{escape(get_url('/' + post.route))}</link>"
		f'<guid isPermaLink="true">{escape(get_url("/" + post.route))}</guid>'
		f"<description>{escape(post.blog_intro or '')}</description>"
		f"<pubDate>{format_datetime(frappe.utils.get_datetime(post.published_on).replace(tzinfo=timezone.utc))}</pubDate></item>\n"
		for post in posts
	)
	return (
		'<?xml version="1.0" encoding="UTF-8"?>\n'
		'<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>\n'
		f"<title>{escape(seo.BUSINESS_NAME)} blog</title><link>{escape(get_url('/blog'))}</link>\n"
		f"<description>{escape(settings.blog_introduction or '')}</description><language>en-za</language>\n"
		f'<atom:link href="{escape(get_url("/" + FEED_PATH))}" rel="self" type="application/rss+xml"/>\n'
		f"{items}</channel></rss>\n"
	)


class CrawlerFileRenderer(BaseRenderer):
	def can_render(self):
		return self.path in (SITEMAP_PATH, ROBOTS_PATH, FEED_PATH)

	def render(self):
		bodies = {
			SITEMAP_PATH: (get_sitemap_xml, "application/xml"),
			FEED_PATH: (get_feed_xml, "application/rss+xml"),
			ROBOTS_PATH: (get_robots_txt, "text/plain"),
		}
		get_body, content_type = bodies[self.path]
		response = Response(get_body(), content_type=f"{content_type}; charset=utf-8")
		response.headers["Cache-Control"] = "public, max-age=3600"
		return response
