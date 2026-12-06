"""The public website inside the ERP (spec 058): shared pages, removed pages, the blog list, approval and images."""

import io
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.website.path_resolver import PathResolver
from PIL import Image
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from portal.patches import import_wordpress_blog, set_up_public_website
from portal.services import blog_approval, blog_images
from portal.tests.utils import make_user
from portal.website import blog, gone

TEST_CATEGORY = "Test Website Category"


def render(path: str, query: str = ""):
	"""What a visitor gets for an address: the status code and the page."""
	frappe.local.request = Request(EnvironBuilder(path=f"/{path}", query_string=query).get_environ())
	frappe.local.form_dict = frappe._dict(
		(pair.split("=")[0], pair.split("=")[1]) for pair in query.split("&") if pair
	)
	_endpoint, renderer = PathResolver(path).resolve()
	response = renderer.render()
	return response.status_code, response.get_data(as_text=True)


class TestPublicPages(FrappeTestCase):
	def test_every_public_page_is_the_landing_pages_look(self):
		for path in (
			"",
			"about",
			"services",
			"projects",
			"contact",
			"blog",
			"privacy",
			"terms-and-conditions",
		):
			status, html = render(path)
			self.assertEqual(status, 200, path)
			self.assertIn('class="site-header"', html, path)
			self.assertIn('class="footer"', html, path)
			self.assertIn('rel="canonical"', html, path)
			self.assertIn("/offer/standard", html, path)

	def test_every_removed_address_answers_gone(self):
		for route in gone.GONE_ROUTES:
			status, html = render(route)
			self.assertEqual(status, 410, route)
			self.assertIn("/offer/standard", html, route)

	def test_the_helper_pages_are_not_reachable_by_their_own_name(self):
		for route in (gone.GONE_PAGE, blog.LIST_PAGE):
			with self.assertRaises(frappe.DoesNotExistError, msg=route):
				render(route)

	def test_the_header_offers_log_in_to_a_guest(self):
		frappe.set_user("Guest")
		_status, html = render("about")
		self.assertIn("Log in", html)

	def test_the_footer_has_social_icons_and_a_login_button(self):
		_status, html = render("about")
		self.assertIn('class="social"', html)
		self.assertGreaterEqual(html.count("<svg"), 4)
		self.assertIn("footer-login", html)

	def test_the_stylesheets_carry_a_version(self):
		_status, html = render("about")
		self.assertRegex(html, r"/assets/portal/css/site\.css\?v=\d+")

	def test_structured_data_names_the_business(self):
		_status, html = render("")
		self.assertIn('"@type": "LocalBusiness"', html)
		self.assertIn("Evergro Landscapers", html)

	def test_website_settings_are_set_once(self):
		set_up_public_website.execute()
		set_up_public_website.execute()
		settings = frappe.get_doc("Website Settings")
		self.assertEqual([row.url for row in settings.top_bar_items][:2], ["/services", "/about"])
		self.assertEqual(len({row.label for row in settings.footer_items}), len(settings.footer_items))
		self.assertEqual(frappe.db.count("Web Page", {"route": "privacy"}), 0)


class TestBlog(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")

	def make_post(self, title: str, published: bool = True) -> str:
		category = frappe.db.get_value("Blog Category", {"title": TEST_CATEGORY}) or (
			frappe.get_doc({"doctype": "Blog Category", "title": TEST_CATEGORY, "published": 1}).insert().name
		)
		blogger = import_wordpress_blog.make_blogger()
		post = frappe.get_doc(
			{
				"doctype": "Blog Post",
				"title": title,
				"blog_category": category,
				"blogger": blogger,
				"content_type": "HTML",
				"content_html": "<p>Text</p>",
				"published": int(published),
			}
		).insert()
		return post.name

	def test_the_list_pages_by_page_size(self):
		for number in range(3):
			self.make_post(f"Paging post {number}")
		with patch.object(blog, "PAGE_SIZE", 2):
			first = blog.get_posts_page(None, 1)
			last = blog.get_posts_page(None, first["page_count"])
		self.assertEqual(len(first["posts"]), 2)
		self.assertGreater(first["page_count"], 1)
		self.assertLessEqual(len(last["posts"]), 2)

	def test_the_newest_post_comes_first(self):
		older = self.make_post("Older post")
		newer = self.make_post("Newer post")
		frappe.db.set_value("Blog Post", older, "published_on", "2020-01-01")
		frappe.db.set_value("Blog Post", newer, "published_on", "2030-01-01")
		self.assertEqual(blog.get_posts_page(None, 1)["posts"][0].name, newer)

	def test_a_draft_is_not_listed(self):
		draft = self.make_post("Unfinished draft", published=False)
		names = [post.name for post in blog.get_posts_page(None, 1)["posts"]]
		self.assertNotIn(draft, names)

	def test_a_page_beyond_the_last_is_not_found(self):
		with self.assertRaises(frappe.DoesNotExistError):
			render("blog", "page=9999")

	def test_the_category_list_shows_only_its_posts(self):
		name = self.make_post("Category post")
		category = frappe.db.get_value("Blog Post", name, "blog_category")
		route = frappe.db.get_value("Blog Category", category, "route")
		status, html = render(route)
		self.assertEqual(status, 200)
		self.assertIn("Category post", html)


class TestBlogApproval(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def make_user_with_role(self, email: str, role: str) -> str:
		make_user(email)
		user = frappe.get_doc("User", email)
		if role not in [row.role for row in user.roles]:
			user.append("roles", {"role": role})
			user.save(ignore_permissions=True)
		return email

	def new_post(self, published: int):
		category = frappe.db.get_value("Blog Category", {"title": TEST_CATEGORY}) or (
			frappe.get_doc({"doctype": "Blog Category", "title": TEST_CATEGORY, "published": 1})
			.insert(ignore_permissions=True)
			.name
		)
		return frappe.get_doc(
			{
				"doctype": "Blog Post",
				"title": f"Approval test {frappe.generate_hash(length=6)}",
				"blog_category": category,
				"blogger": import_wordpress_blog.make_blogger(),
				"content_type": "HTML",
				"content_html": "<p>Text</p>",
				"published": published,
			}
		)

	def test_a_writer_cannot_publish(self):
		frappe.set_user(self.make_user_with_role("blog-writer@example.com", "Blogger"))
		with self.assertRaises(frappe.PermissionError):
			self.new_post(published=1).insert()

	def test_a_writer_can_save_a_draft(self):
		frappe.set_user(self.make_user_with_role("blog-writer@example.com", "Blogger"))
		post = self.new_post(published=0).insert()
		self.assertEqual(post.workflow_state, "Draft")
		self.assertFalse(post.published)

	def test_an_approver_can_publish(self):
		frappe.set_user(self.make_user_with_role("blog-approver@example.com", blog_approval.APPROVER_ROLE))
		post = self.new_post(published=1).insert(ignore_permissions=True)
		self.assertTrue(post.published)

	def test_new_posts_have_comments_and_likes_off(self):
		meta = frappe.get_meta("Blog Post")
		self.assertEqual(str(meta.get_field("disable_comments").default), "1")
		self.assertEqual(str(meta.get_field("disable_likes").default), "1")


class TestBlogImport(FrappeTestCase):
	def test_the_import_makes_the_post_once(self):
		import_wordpress_blog.execute()
		import_wordpress_blog.execute()
		post = import_wordpress_blog.read_meta()
		self.assertEqual(frappe.db.count("Blog Post", {"title": post["title"]}), 1)
		route = frappe.db.get_value("Blog Post", {"title": post["title"]}, "route")
		settings = frappe.get_doc("Website Settings")
		redirects = [row for row in settings.route_redirects if row.source == post["wordpress_slug"]]
		self.assertEqual(len(redirects), 1)
		self.assertEqual(redirects[0].target, f"/{route}")

	def test_the_imported_text_points_at_our_images(self):
		import_wordpress_blog.execute()
		post = import_wordpress_blog.read_meta()
		text = frappe.db.get_value("Blog Post", {"title": post["title"]}, "content_html")
		self.assertNotIn("IMAGE:", text)
		self.assertNotIn("wp-content", text)
		self.assertIn("/files/", text)


class TestBlogImages(FrappeTestCase):
	def upload(self, extension: str, size: tuple[int, int], attached_to: str | None):
		buffer = io.BytesIO()
		Image.new("RGB", size, "green").save(buffer, "PNG" if extension == "png" else "JPEG")
		return frappe.get_doc(
			{
				"doctype": "File",
				"file_name": f"website-test-{frappe.generate_hash(length=6)}.{extension}",
				"content": buffer.getvalue(),
				"is_private": 0,
				"attached_to_doctype": attached_to,
				"attached_to_name": "x" if attached_to else None,
			}
		).insert(ignore_permissions=True)

	def test_a_blog_image_becomes_a_small_webp(self):
		file = self.upload("png", (3200, 2000), "Blog Post")
		self.assertTrue(file.file_url.endswith(".webp"))
		with Image.open(file.get_full_path()) as image:
			self.assertEqual(image.format, "WEBP")
			self.assertLessEqual(image.width, blog_images.MAX_WIDTH)

	def test_other_images_are_left_alone(self):
		file = self.upload("png", (400, 300), "Customer")
		self.assertTrue(file.file_url.endswith(".png"))

	def test_a_private_blog_image_is_left_alone(self):
		buffer = io.BytesIO()
		Image.new("RGB", (400, 300)).save(buffer, "PNG")
		file = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "website-private.png",
				"content": buffer.getvalue(),
				"is_private": 1,
				"attached_to_doctype": "Blog Post",
				"attached_to_name": "x",
			}
		).insert(ignore_permissions=True)
		self.assertTrue(file.file_url.endswith(".png"))
