"""What search engines and social networks read from the public website, and its contact form (spec 058)."""

import json
import re
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.website.path_resolver import PathResolver
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from portal.patches import import_wordpress_blog
from portal.services import contact_form
from portal.tests.test_website import render
from portal.website import crawlers, gone, images, seo

PUBLIC_PAGES = ("", "about", "services", "projects", "contact", "blog", "privacy", "terms-and-conditions")
CONTACT = {
	"name": "Sipho Test",
	"phone": "082 123 4567",
	"email": "sipho-contact-form@example.com",
	"message": "Please quote for a hedge.",
	"consent": 1,
}


def get_json_ld(html: str) -> list[dict]:
	return [
		json.loads(raw) for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html)
	]


class TestPageHead(FrappeTestCase):
	def setUp(self):
		import_wordpress_blog.execute()
		frappe.set_user("Guest")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_every_page_has_one_title_one_description_one_h1_and_a_canonical(self):
		titles, descriptions = set(), set()
		for path in PUBLIC_PAGES:
			_status, html = render(path)
			self.assertEqual(html.count("<title>"), 1, path)
			self.assertEqual(len(re.findall(r'<meta name="description"', html)), 1, path)
			self.assertEqual(len(re.findall(r"<h1[ >]", html)), 1, path)
			self.assertEqual(len(re.findall(r'rel="canonical"', html)), 1, path)
			titles.add(re.search(r"<title>(.*?)</title>", html).group(1))
			descriptions.add(re.search(r'<meta name="description" content="(.*?)">', html).group(1))
		self.assertEqual(len(titles), len(PUBLIC_PAGES), "every title is its own")
		self.assertEqual(len(descriptions), len(PUBLIC_PAGES), "every description is its own")

	def test_the_terms_page_has_its_own_title_and_is_in_the_sitemap(self):
		_status, html = render("terms-and-conditions")
		self.assertIn("<title>Terms and Conditions | Evergro Landscapers</title>", html)
		self.assertIn("/terms-and-conditions", crawlers.get_sitemap_xml())

	def test_the_canonical_follows_the_host_name_setting(self):
		with patch.dict(frappe.local.conf, {"host_name": "https://landscapers.example.test"}):
			_status, html = render("about")
			sitemap = crawlers.get_sitemap_xml()
			robots = crawlers.get_robots_txt()
		# Frappe adds the web server port to a host name without one when it is not in production mode
		self.assertRegex(
			html, r'<link rel="canonical" href="https://landscapers\.example\.test(:\d+)?/about">'
		)
		self.assertRegex(sitemap, r"<loc>https://landscapers\.example\.test(:\d+)?/about</loc>")
		self.assertRegex(robots, r"Sitemap: https://landscapers\.example\.test(:\d+)?/sitemap\.xml")

	def test_social_cards_and_the_language_are_set(self):
		_status, html = render("services")
		for tag in ("og:title", "og:description", "og:image", "og:url", "twitter:card", "twitter:image"):
			self.assertIn(tag, html)
		self.assertIn('content="en_ZA"', html)
		self.assertIn('rel="alternate" type="application/rss+xml"', html)

	def test_the_business_data_has_an_international_phone_and_no_invented_rating(self):
		with patch("portal.website.seo.google_rating.get_rating", return_value=None):
			_status, html = render("")
		business = next(item for item in get_json_ld(html) if item.get("@type") == "LocalBusiness")
		self.assertRegex(business["telephone"], r"^\+27\d{9}$")
		self.assertNotIn("aggregateRating", business)

	def test_the_head_is_built_in_a_job_with_no_web_request(self):
		# An emailed invoice's PDF is rendered by the scheduler or the queue, which have no request (found 2026-12-16)
		with patch.object(frappe.local, "request", None, create=True):
			self.assertIsNone(seo.get_breadcrumbs({}, "Invoice"))
			self.assertIn("<meta", seo.get_head({}, {}, []))

	def test_the_business_data_has_a_price_range_and_a_two_letter_country(self):
		address = {
			"address_line1": "1 Test Road",
			"city": "Heidelberg",
			"state": "Gauteng",
			"pincode": "1441",
			"country": "South Africa",
		}
		data = seo.get_business(
			{"phone": "082 925 4447", "email": "hello@example.test", "address": address}, []
		)
		self.assertEqual(data["priceRange"], "$$")
		self.assertEqual(data["address"]["addressCountry"], "ZA")
		blank = seo.get_postal_address({**address, "country": None})
		self.assertIsNone(blank["addressCountry"])

	def test_the_rating_in_the_data_is_the_google_rating(self):
		with patch("portal.website.seo.google_rating.get_rating", return_value={"rating": 4.9, "count": 25}):
			_status, html = render("")
		business = next(item for item in get_json_ld(html) if item.get("@type") == "LocalBusiness")
		self.assertEqual(business["aggregateRating"]["reviewCount"], 25)

	def test_a_post_has_article_and_breadcrumb_data_and_one_description(self):
		route = frappe.db.get_value("Blog Post", {"published": 1}, "route")
		_status, html = render(route)
		types = [item["@type"] for item in get_json_ld(html)]
		self.assertIn("Article", types)
		self.assertIn("BreadcrumbList", types)
		self.assertEqual(len(re.findall(r'<meta name="description"', html)), 1)
		self.assertIn('property="og:type" content="article"', html)

	def test_international_phone_numbers(self):
		self.assertEqual(seo.get_international_phone("082 925 4447"), "+27829254447")
		self.assertEqual(seo.get_international_phone("27829254447"), "+27829254447")
		self.assertIsNone(seo.get_international_phone(None))


class TestCrawlerFiles(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		import_wordpress_blog.execute()
		frappe.local.request = Request(EnvironBuilder(path="/sitemap.xml").get_environ())

	def test_the_sitemap_lists_pages_and_posts_and_no_removed_route(self):
		sitemap = crawlers.get_sitemap_xml()
		for route in ("/about", "/services", "/projects", "/contact", "/privacy", "/blog"):
			self.assertRegex(sitemap, rf"<loc>[^<]*{route}</loc>")
		self.assertIn("/blog/lawn-care/the-secret-to-a-greener-lawn", sitemap)
		for route in (*gone.GONE_ROUTES, "portal", "quote"):
			self.assertNotRegex(sitemap, rf"<loc>[^<]*/{route}[/<]", route)

	def test_robots_blocks_the_apps_not_the_pages_and_names_the_sitemap(self):
		robots = crawlers.get_robots_txt()
		self.assertNotIn("Disallow: /login", robots)
		self.assertTrue(robots.rstrip().endswith("/sitemap.xml"))

	def test_the_feed_lists_the_post_with_a_valid_date(self):
		feed = crawlers.get_feed_xml()
		self.assertIn("<title>The Secret to a Greener Lawn in South African Summers</title>", feed)
		self.assertIn("<pubDate>Sun, 28 Sep 2025", feed)

	def test_customer_quote_and_offer_step_pages_are_noindex(self):
		for path in ("/portal/home", "/quote/SAL-QTN-1", "/offer/standard/questions", "/refer/ABC123"):
			self.assertFalse(seo.is_indexable(path), path)
		for path in ("/", "/blog", "/privacy", "/about", "/login", "/offer/standard"):
			self.assertTrue(seo.is_indexable(path), path)

	def test_the_noindex_header_is_set_for_a_quote_link_and_an_error(self):
		class Response:
			def __init__(self, status):
				self.status_code, self.headers = status, {}

		frappe.local.request = frappe._dict(path="/quote/SAL-QTN-1")
		self.assertIn("noindex", seo.add_robots_header(Response(200)).headers["X-Robots-Tag"])
		frappe.local.request = frappe._dict(path="/about")
		self.assertNotIn("X-Robots-Tag", seo.add_robots_header(Response(200)).headers)
		self.assertIn("noindex", seo.add_robots_header(Response(404)).headers["X-Robots-Tag"])


class TestOldAddresses(FrappeTestCase):
	def test_the_old_post_address_moves_once_and_removed_pages_are_gone(self):
		frappe.set_user("Administrator")
		import_wordpress_blog.execute()
		slug = import_wordpress_blog.read_meta()["wordpress_slug"]
		frappe.local.request = Request(EnvironBuilder(path=f"/{slug}").get_environ())
		_endpoint, renderer = PathResolver(slug).resolve()
		response = renderer.render()
		self.assertEqual(response.status_code, 301)
		self.assertTrue(response.headers["Location"].startswith("/blog/lawn-care/"))
		for route in ("shop", "cart", "checkout", "my-account", "welcome", "estimate"):
			status, _html = render(route)
			self.assertEqual(status, 410, route)

	def test_no_public_page_loads_a_picture_from_another_site(self):
		hosts = re.compile(r'<img[^>]+src="https?://(?!fonts\.)(?!lh3\.googleusercontent)[^"]+"')
		for path in PUBLIC_PAGES:
			_status, html = render(path)
			self.assertIsNone(hosts.search(html), path)
			self.assertNotIn("unsplash", html, path)


class TestBlogImages(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")

	def test_images_get_lazy_loading_and_their_size(self):
		import_wordpress_blog.execute()
		src = re.search(
			r'src="(/files/[^"]+)"', frappe.db.get_value("Blog Post", {"published": 1}, "content_html")
		).group(1)
		html = images.add_image_attributes(f'<p><img src="{src}" alt="x"></p>')
		self.assertIn('loading="lazy"', html)
		self.assertRegex(html, r'width="\d+" height="\d+"')

	def test_an_image_that_has_them_is_left_alone(self):
		tag = '<img src="/files/a.webp" alt="" loading="eager" decoding="sync" width="1" height="1">'
		self.assertEqual(images.add_image_attributes(tag), tag)


class TestContactPage(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Guest")
		self.remove_leads()

	def tearDown(self):
		frappe.set_user("Administrator")
		self.remove_leads()

	def remove_leads(self):
		for lead in frappe.get_all("CRM Lead", filters={"email": CONTACT["email"]}, pluck="name"):
			frappe.db.delete("FCRM Note", {"reference_docname": lead})
			frappe.delete_doc("CRM Lead", lead, ignore_permissions=True, force=True)

	def test_the_page_shows_the_company_phone_and_whatsapp(self):
		company = frappe.defaults.get_global_default("company")
		with patch.object(frappe, "get_cached_value", wraps=frappe.get_cached_value) as read:
			_status, html = render("contact")
		self.assertTrue(read.called)
		phone, whatsapp = frappe.db.get_value("Company", company, ["phone_no", "custom_whatsapp"])
		self.assertIn(f"tel:{phone.replace(' ', '')}", html)
		if whatsapp:
			self.assertIn(f"https://wa.me/{whatsapp}", html)
		self.assertIn('id="contact-form"', html)

	def test_a_message_makes_a_lead_with_a_note_and_escapes_the_text(self):
		contact_form.submit_message({**CONTACT, "message": "Hello <script>x</script>"})
		lead = frappe.get_doc("CRM Lead", {"email": CONTACT["email"]})
		self.assertEqual(lead.source, contact_form.LEAD_SOURCE)
		note = frappe.get_all("FCRM Note", filters={"reference_docname": lead.name}, fields=["content"])
		self.assertEqual(len(note), 1)
		self.assertNotIn("<script>", note[0].content)

	def test_the_same_person_writing_twice_adds_a_note_not_a_lead(self):
		contact_form.submit_message(CONTACT)
		contact_form.submit_message(CONTACT)
		self.assertEqual(frappe.db.count("CRM Lead", {"email": CONTACT["email"]}), 1)

	def test_a_filled_hidden_field_stores_nothing(self):
		contact_form.submit_message({**CONTACT, "website": "http://spam.example"})
		self.assertEqual(frappe.db.count("CRM Lead", {"email": CONTACT["email"]}), 0)

	def test_bad_details_are_refused(self):
		for change in (
			{"name": ""},
			{"phone": "12"},
			{"email": "no"},
			{"message": ""},
			{"message": "x" * 2001},
			{"consent": 0},
		):
			with self.subTest(change=change), self.assertRaises(contact_form.InvalidContactMessage):
				contact_form.submit_message({**CONTACT, **change})
		self.assertEqual(frappe.db.count("CRM Lead", {"email": CONTACT["email"]}), 0)

	def test_the_method_is_public_and_rate_limited(self):
		from portal.api import promo

		self.assertIn(promo.submit_contact_message, frappe.guest_methods)
		self.assertTrue(hasattr(promo.submit_contact_message, "__wrapped__"))
