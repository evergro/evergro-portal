"""Which addresses rank, what the sitemap and robots.txt say, and the offer landing pages (spec 059)."""

import html as html_text
import json
import re
from pathlib import Path
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from portal.patches import import_wordpress_blog, simplify_robots_rules
from portal.tests.test_offers import make_campaign
from portal.tests.test_website import render
from portal.website import crawlers, gone, indexing, seo, site_map

# Every row says what a crawler is told about an address. The policy table in portal/website/indexing.py is the source
POLICY = (
	("/", True),
	("/about", True),
	("/services", True),
	("/projects", True),
	("/contact", True),
	("/blog", True),
	("/blog/lawn-care/a-post", True),
	("/privacy", True),
	("/terms-and-conditions", True),
	("/login", True),
	("/site-map", True),
	("/offer/spring-special", True),
	("/offer/spring-special/", True),
	("/offer/spring-special/questions", False),
	("/offer/spring-special/plan?ref=ABC", False),
	("/refer/ABC123", False),
	("/app", False),
	("/app/customer/view/list", False),
	("/desk", False),
	("/crm/leads", False),
	("/raven", False),
	("/api/method/frappe.ping", False),
	("/portal", False),
	("/portal/home", False),
	("/quote/SAL-QTN-1", False),
	("/quote/SAL-QTN-1?key=abc", False),
	("/me", False),
	("/update-password", False),
	("/printview", False),
	("/private/files/secret.pdf", False),
	("/paystack-checkout/ref", False),
)


class Response:
	def __init__(self, status):
		self.status_code, self.headers = status, {}


class TestIndexingPolicy(FrappeTestCase):
	def test_policy_table(self):
		for path, expected in POLICY:
			self.assertEqual(indexing.is_indexable(path), expected, path)

	def test_a_wiki_space_is_an_employee_page(self):
		with patch.object(indexing, "get_wiki_routes", return_value=["evergro", "docs"]):
			self.assertFalse(indexing.is_indexable("/evergro/some-page"))
			self.assertFalse(indexing.is_indexable("/docs"))
			self.assertTrue(indexing.is_indexable("/services"))

	def test_the_header_follows_the_table(self):
		for path, expected in POLICY:
			frappe.local.request = frappe._dict(path=path.split("?")[0])
			headers = seo.add_robots_header(Response(200)).headers
			self.assertEqual("X-Robots-Tag" not in headers, expected, path)
			if not expected:
				self.assertIn("noindex", headers["X-Robots-Tag"])
		frappe.local.request = frappe._dict(path="/about")
		self.assertIn("noindex", seo.add_robots_header(Response(404)).headers["X-Robots-Tag"])

	def test_every_page_in_the_sitemap_table_is_indexable_and_none_is_gone(self):
		for route, _label, _modified in indexing.PAGES:
			self.assertTrue(indexing.is_indexable("/" + route), route)
			self.assertNotIn(route, gone.GONE_ROUTES)

	def test_the_legal_pages_are_dated_with_the_policy_date(self):
		from portal.website.policy import POLICY_LAST_UPDATED

		legal = {route: modified for route, _label, modified in indexing.PAGES}
		for route in ("privacy", "terms-and-conditions"):
			self.assertEqual(frappe.utils.getdate(POLICY_LAST_UPDATED).isoformat(), legal[route])


class TestRobots(FrappeTestCase):
	def test_only_the_api_is_blocked_and_the_sitemap_is_named(self):
		frappe.db.set_single_value("Website Settings", "robots_txt", simplify_robots_rules.SECOND_VERSION)
		simplify_robots_rules.execute()
		simplify_robots_rules.execute()
		robots = crawlers.get_robots_txt()
		self.assertEqual(
			[line for line in robots.splitlines() if line.startswith("Disallow")], ["Disallow: /api/"]
		)
		self.assertTrue(robots.rstrip().endswith("/sitemap.xml"))
		for stale in ("wp-admin", "Content-Signal", "GPTBot", "sitemap_index"):
			self.assertNotIn(stale, robots)

	def test_a_rule_an_owner_edited_is_kept(self):
		frappe.db.set_single_value("Website Settings", "robots_txt", "User-agent: *\nDisallow: /custom\n")
		simplify_robots_rules.execute()
		self.assertIn("/custom", crawlers.get_robots_txt())


class TestSitemap(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		import_wordpress_blog.execute()
		make_campaign("seo-running", custom_end_date=add_days(nowdate(), 5))
		make_campaign("seo-members", custom_audience="Existing clients")
		make_campaign("seo-ended", custom_end_date=add_days(nowdate(), -1))
		make_campaign("seo-referral", custom_reward_type="Referral discount", custom_referral_percent=10)

	def test_the_sitemap_lists_what_ranks_with_a_real_date_and_nothing_private(self):
		sitemap = crawlers.get_sitemap_xml()
		locations = re.findall(r"<loc>https?://[^/]+(/[^<]*)</loc>", sitemap)
		for path in ("/", "/about", "/login", "/site-map", "/blog", "/offer/seo-running"):
			self.assertIn(path, locations)
		self.assertTrue(any(path.startswith("/blog/lawn-care/") for path in locations))
		for path in ("/offer/seo-members", "/offer/seo-ended", "/offer/seo-referral"):
			self.assertNotIn(path, locations)
		for path in locations:
			self.assertTrue(indexing.is_indexable(path), path)
			self.assertNotIn(path.strip("/"), gone.GONE_ROUTES)
		self.assertEqual(sitemap.count("<lastmod>"), sitemap.count("<loc>"))
		for date in re.findall(r"<lastmod>(.*?)</lastmod>", sitemap):
			self.assertRegex(date, r"^\d{4}-\d{2}-\d{2}$")

	def test_a_post_is_dated_when_it_changed(self):
		route = frappe.get_all("Blog Post", filters={"published": 1}, pluck="route", limit=1)[0]
		modified = frappe.db.get_value("Blog Post", {"route": route}, "modified")
		self.assertIn(f"<lastmod>{modified:%Y-%m-%d}</lastmod>", crawlers.get_sitemap_xml())

	def test_the_site_map_page_lists_the_same_pages(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")
		status, html = render("site-map")
		self.assertEqual(status, 200)
		for entry in crawlers.get_sitemap_entries():
			if not entry["route"].startswith("blog/"):
				self.assertIn(f'href="/{entry["route"]}"', html, entry["route"])
		self.assertIn("/offer/seo-running", html)
		self.assertNotIn("/offer/seo-members", html)
		self.assertEqual(len(re.findall(r"<h1[ >]", html)), 1)
		self.assertTrue(site_map.get_groups())

	def test_the_sitemap_lists_the_standard_offer_once_and_never_the_bare_offer_address(self):
		locations = re.findall(r"<loc>https?://[^/]+(/[^<]*)</loc>", crawlers.get_sitemap_xml())
		self.assertEqual(locations.count("/offer/standard"), 1)
		self.assertNotIn("/offer", locations)

	def test_a_page_that_does_not_exist_is_a_friendly_404_that_links_to_the_offer(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")
		status, html = render("no-such-page-at-all")
		self.assertEqual(status, 404)
		self.assertIn("/offer/standard", html)
		self.assertIn("We cannot find that page", html)
		self.assertIn("noindex", seo.add_robots_header(Response(404)).headers["X-Robots-Tag"])

	def test_an_offer_address_that_names_no_offer_is_the_same_friendly_404(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")
		from frappe.website.serve import get_response

		frappe.local.request = Request(EnvironBuilder(path="/offer/no-such-offer").get_environ())
		frappe.local.form_dict = frappe._dict()
		response = get_response("offer/no-such-offer")
		html = response.get_data(as_text=True)
		self.assertEqual(response.status_code, 404)
		self.assertIn("We cannot find that page", html)
		self.assertNotIn("Uncaught Server Exception", html)

	def test_every_page_links_to_the_site_map_in_its_footer(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")
		_status, html = render("about")
		self.assertIn('href="/site-map"', html)


class TestOfferPage(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_campaign(
			"seo-landing",
			custom_headline="Your first cut is on us",
			custom_offer_text="Sign up for weekly lawn care and the crew cuts your lawn the first time for free.",
			custom_hero_image="/files/hero.jpg",
			custom_end_date=add_days(nowdate(), 5),
		)
		make_campaign("seo-members-only", custom_audience="Existing clients", custom_headline="Secret deal")

	def setUp(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")

	def head(self, path):
		_status, html = render(path)
		return html

	def test_the_landing_page_has_its_own_head_without_javascript(self):
		html = self.head("offer/seo-landing")
		title = html_text.unescape(re.search(r"<title>(.*?)</title>", html).group(1))
		description = html_text.unescape(
			re.search(r'<meta name="description" content="(.*?)">', html).group(1)
		)
		self.assertEqual(title, "Your first cut is on us | Evergro Landscapers")
		self.assertTrue(120 <= len(description) <= 160, len(description))
		self.assertIn("first time for free", description)
		self.assertRegex(html, r'<link rel="canonical" href="https?://[^"]+/offer/seo-landing">')
		self.assertIn("index, follow", html)
		self.assertNotIn("noindex", html)
		self.assertIn('property="og:title" content="Your first cut is on us | Evergro Landscapers"', html)
		self.assertIn("<noscript><h1>Your first cut is on us</h1>", html)
		self.assertEqual(html.count("<title>"), 1)

	def test_the_landing_page_has_offer_data_from_the_campaign_only(self):
		html = self.head("offer/seo-landing")
		service = next(
			json.loads(raw)
			for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html)
			if '"Service"' in raw
		)
		self.assertEqual(service["name"], "Your first cut is on us")
		self.assertEqual(service["offers"]["@type"], "Offer")
		self.assertEqual(service["offers"]["validThrough"], add_days(nowdate(), 5))
		self.assertNotIn("price", service["offers"])
		self.assertTrue(service["image"].endswith("/files/hero.jpg"))

	def test_a_step_is_noindex_and_names_the_landing_page(self):
		for step in ("questions", "plan", "details"):
			html = self.head(f"offer/seo-landing/{step}")
			self.assertIn('<meta name="robots" content="noindex, nofollow">', html, step)
			self.assertRegex(html, r'<link rel="canonical" href="https?://[^"]+/offer/seo-landing">', step)
			self.assertNotIn("<noscript><h1>", html, step)

	def test_a_members_only_offer_shows_nothing_of_the_campaign_and_is_noindex(self):
		html = self.head("offer/seo-members-only")
		self.assertNotIn("Secret deal", html)
		self.assertIn("noindex", html)

	def test_the_portal_has_a_plain_title_and_is_noindex(self):
		frappe.set_user("Administrator")
		html = self.head("portal/home")
		self.assertIn("<title>Customer Portal | Evergro Landscapers</title>", html)
		self.assertIn("noindex", html)

	def test_the_header_is_set_for_the_step_but_not_the_landing_page(self):
		for path, expected in (("/offer/seo-landing", False), ("/offer/seo-landing/plan", True)):
			frappe.local.request = Request(EnvironBuilder(path=path).get_environ())
			headers = seo.add_robots_header(Response(200)).headers
			self.assertEqual("X-Robots-Tag" in headers, expected, path)


class TestLoginRedirectAndMissingPages(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")

	def test_the_guest_redirect_keeps_the_query_and_encodes_it(self):
		from portal.www.portal.index import get_login_url

		frappe.local.request = Request(
			EnvironBuilder(
				path="/portal/account/payments/checkout", query_string="invoice=ACC-SINV-1&first=1"
			).get_environ()
		)
		url = get_login_url("/portal/account/payments/checkout")
		self.assertEqual(
			url,
			"/login?redirect-to=%2Fportal%2Faccount%2Fpayments%2Fcheckout%3Finvoice%3DACC-SINV-1%26first%3D1",
		)
		frappe.local.request = Request(EnvironBuilder(path="/portal").get_environ())
		self.assertEqual(get_login_url("/portal"), "/login?redirect-to=%2Fportal")

	def test_the_login_page_only_follows_a_path_on_this_site(self):
		source = (Path(frappe.get_app_path("portal", "www")) / "login.html").read_text()
		self.assertIn(r"/^\/(?![\/\\])/.test(redirectTo)", source)

	def test_tag_author_category_and_an_unknown_blog_category_are_404(self):
		for path in ("tag/lawn", "author/admin", "category/lawn-care", "blog/no-such-category"):
			status, html = render(path)
			self.assertEqual(status, 404, path)
			self.assertIn("We cannot find that page", html, path)

	def test_an_error_page_has_no_canonical_and_is_never_indexed_or_shared_between_addresses(self):
		_first_status, first = render("tag/first-address")
		_status, second = render("tag/second-address")
		for html in (first, second):
			self.assertNotIn("canonical", html)
			self.assertIn('<meta name="robots" content="noindex, nofollow">', html)
			self.assertNotIn("index, follow", html)
			self.assertNotIn("first-address", html)
		_status, gone_html = render("estimate")
		self.assertNotIn("canonical", gone_html)
		self.assertIn("noindex", gone_html)

	def test_every_campaign_gets_a_slug_and_the_patch_fills_only_empty_ones(self):
		from portal.patches import fill_missing_offer_slugs

		campaign = make_campaign("seo-patch-slug")
		frappe.db.set_value("Campaign", campaign.name, "custom_slug", "")
		fill_missing_offer_slugs.execute()
		slug = frappe.db.get_value("Campaign", campaign.name, "custom_slug")
		self.assertTrue(slug)
		fill_missing_offer_slugs.execute()
		self.assertEqual(frappe.db.get_value("Campaign", campaign.name, "custom_slug"), slug)
		self.assertTrue(make_campaign("").custom_slug)
