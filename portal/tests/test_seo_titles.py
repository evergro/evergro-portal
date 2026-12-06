"""Titles and descriptions stay inside what Google shows (spec 059)."""

import html as html_text
import re

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.patches import import_wordpress_blog
from portal.tests.test_website import render
from portal.website import seo, titles

PUBLIC_PAGES = (
	"",
	"about",
	"services",
	"projects",
	"contact",
	"blog",
	"privacy",
	"terms-and-conditions",
	"login",
)
LONG = "Everything You Need to Know About Keeping a Kikuyu Lawn Green Through a Dry Gauteng Winter"


def read_head(path: str) -> tuple[str, str]:
	_status, html = render(path)
	title = re.search(r"<title>(.*?)</title>", html).group(1)
	description = re.search(r'<meta name="description" content="(.*?)">', html).group(1)
	return html_text.unescape(title), html_text.unescape(description)


class TestTitleBuilder(FrappeTestCase):
	def test_title_table(self):
		cases = [
			("Lawn Care in Heidelberg", titles.SITE_SUFFIX, "Lawn Care in Heidelberg | Evergro Landscapers"),
			# The suffix would pass 60, so it goes
			("Landscaping and Lawn Care Services in Gauteng", titles.SITE_SUFFIX, None),
			(LONG, titles.SITE_SUFFIX, None),
			(LONG, titles.BLOG_SUFFIX, None),
			("Short post", titles.BLOG_SUFFIX, "Short post | Evergro Blog"),
			("Already | Evergro Landscapers", titles.SITE_SUFFIX, "Already | Evergro Landscapers"),
			("", titles.SITE_SUFFIX, "Evergro Landscapers | Evergro Landscapers"),
			("A" * 90, titles.SITE_SUFFIX, None),
			("<b>Tags</b> removed", titles.SITE_SUFFIX, "Tags removed | Evergro Landscapers"),
		]
		for specific, suffix, expected in cases:
			title = titles.build_title(specific, suffix)
			self.assertLessEqual(len(title), 60, specific)
			if expected:
				self.assertEqual(title, expected)

	def test_a_long_title_is_cut_at_a_word_and_drops_the_suffix(self):
		title = titles.build_title(LONG)
		self.assertTrue(LONG.startswith(title))
		self.assertEqual(LONG[len(title)], " ", "never cut inside a word")
		self.assertNotIn("Evergro", title)

	def test_description_table(self):
		long_text = "Lawn care and garden advice. " * 20
		for text in ("", "Short.", "x " * 30, "Lawn tips for Gauteng", long_text, "<p>" + long_text + "</p>"):
			description = titles.build_description(text)
			self.assertGreaterEqual(len(description), 120, repr(text[:20]))
			self.assertLessEqual(len(description), 160, repr(text[:20]))
		self.assertTrue(titles.build_description(long_text).endswith("…"))
		self.assertNotIn("<", titles.build_description("<p>Hello</p>"))

	def test_frappes_title_prefix_is_not_added_to_ours(self):
		context = frappe._dict(
			title="Evergro Landscapers | Lawn care - About Us", title_prefix="Evergro Landscapers | Lawn care"
		)
		self.assertEqual(seo.get_title(context), "About Us | Evergro Landscapers")

	def test_an_edited_post_title_wins_and_frappes_automatic_cut_does_not(self):
		post = frappe._dict(doctype="Blog Post", title=LONG, meta_title=LONG[:60])
		self.assertEqual(seo.get_title(post), titles.build_title(LONG, titles.BLOG_SUFFIX))
		post.meta_title = "Keep a Kikuyu Lawn Green in Winter"
		self.assertEqual(seo.get_title(post), "Keep a Kikuyu Lawn Green in Winter | Evergro Blog")

	def test_the_posts_own_intro_is_used_when_the_description_is_the_automatic_cut(self):
		intro = "Kikuyu lawns need less water than you think. " * 4
		post = frappe._dict(
			doctype="Blog Post", blog_intro=intro.strip(), meta_description=intro.strip()[:140]
		)
		self.assertIn(intro.strip()[:150], seo.get_description(post))


class TestPublicPageHeads(FrappeTestCase):
	def setUp(self):
		import_wordpress_blog.execute()
		frappe.set_user("Guest")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_every_public_page_has_a_title_and_description_inside_the_limits(self):
		seen_titles, seen_descriptions = set(), set()
		for path in PUBLIC_PAGES:
			title, description = read_head(path)
			self.assertGreaterEqual(len(title), 30, path)
			self.assertLessEqual(len(title), 60, path)
			self.assertGreaterEqual(len(description), 120, path)
			self.assertLessEqual(len(description), 160, path)
			self.assertNotIn(" - ", title, f"{path}: Frappe's prefix")
			seen_titles.add(title)
			seen_descriptions.add(description)
		self.assertEqual(len(seen_titles), len(PUBLIC_PAGES))
		self.assertEqual(len(seen_descriptions), len(PUBLIC_PAGES))

	def test_the_open_graph_and_twitter_titles_are_the_page_title(self):
		for path in ("about", "blog"):
			title, _description = read_head(path)
			_status, html = render(path)
			for tag in ("og:title", "twitter:title"):
				self.assertIn(f'content="{title}"', re.search(rf'<meta [^>]*"{tag}"[^>]*>', html).group(0))

	def test_a_blog_category_and_post_are_inside_the_limits(self):
		post = frappe.get_all("Blog Post", filters={"published": 1}, fields=["route"], limit=1)[0]
		category_route = post.route.rsplit("/", 1)[0]
		for path in (post.route, category_route):
			title, description = read_head(path)
			self.assertLessEqual(len(title), 60, path)
			self.assertGreaterEqual(len(description), 120, path)
			self.assertLessEqual(len(description), 160, path)
		self.assertNotEqual(read_head(category_route)[1], read_head("blog")[1])
