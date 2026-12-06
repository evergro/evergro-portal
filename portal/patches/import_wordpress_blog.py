"""Brings the one WordPress blog post, with its images, into the ERP blog (spec 058).

The post is `website/blog_import/`: its text, its facts and its images as webp. Images become public Files and the text
points at them. Nothing is made twice, and a post a person has since edited is left alone."""

import json
import os

import frappe
from frappe.utils.fixtures import sync_fixtures

from portal.services import offers

CATEGORY = "Lawn Care"
BLOGGER_SHORT_NAME = "evergro-landscapers"
FOLDER = "blog_import"


def execute():
	# The review workflow, and so the post's `workflow_state` field, must exist before the post is made
	sync_fixtures("portal")
	post = read_meta()
	set_blog_settings()
	category = make_category()
	blogger = make_blogger()
	if not frappe.db.exists("Blog Post", {"title": post["title"]}):
		make_post(post, category, blogger)
	make_redirect(post)


def set_blog_settings() -> None:
	"""The blog's heading text and the estimate button under every post. Each is set only while empty."""
	settings = frappe.get_doc("Blog Settings")
	defaults = {
		"blog_title": "Blog",
		"blog_introduction": "Lawn care and garden advice from our team in Heidelberg and across Gauteng.",
		"title": "Want your lawn looked after?",
		"subtitle": "Enter your address, see your price and sign up online.",
		"cta_label": "Get a free estimate",
		"cta_url": f"/offer/{offers.STANDARD_SLUG}",
	}
	for fieldname, value in defaults.items():
		if not settings.get(fieldname):
			settings.set(fieldname, value)
	if not settings.show_cta_in_blog:
		settings.show_cta_in_blog = 1
	settings.save(ignore_permissions=True)


def get_import_path(*parts: str) -> str:
	return os.path.join(frappe.get_app_path("portal"), "website", FOLDER, *parts)


def read_meta() -> dict:
	with open(get_import_path("post.json")) as handle:
		return json.load(handle)


def make_category() -> str:
	"""The category's name is its scrubbed title, so it is found by title."""
	name = frappe.db.get_value("Blog Category", {"title": CATEGORY})
	if name:
		return name
	return (
		frappe.get_doc({"doctype": "Blog Category", "title": CATEGORY, "published": 1})
		.insert(ignore_permissions=True)
		.name
	)


def make_blogger() -> str:
	if not frappe.db.exists("Blogger", BLOGGER_SHORT_NAME):
		frappe.get_doc(
			{"doctype": "Blogger", "short_name": BLOGGER_SHORT_NAME, "full_name": "Evergro Landscapers"}
		).insert(ignore_permissions=True)
	return BLOGGER_SHORT_NAME


def make_image_file(name: str) -> str:
	"""The public address of an imported image, made once."""
	existing = frappe.db.get_value("File", {"file_name": name, "is_private": 0}, "file_url")
	if existing:
		return existing
	with open(get_import_path("images", name), "rb") as handle:
		file = frappe.get_doc(
			{"doctype": "File", "file_name": name, "content": handle.read(), "is_private": 0}
		).insert(ignore_permissions=True)
	return file.file_url


def make_post(post: dict, category: str, blogger: str) -> None:
	with open(get_import_path(f"{post['wordpress_slug']}.html")) as handle:
		text = handle.read()
	for name in sorted(os.listdir(get_import_path("images")), key=len, reverse=True):
		text = text.replace(f"IMAGE:{name}", make_image_file(name))
	post_doc = frappe.get_doc(
		{
			"doctype": "Blog Post",
			"title": post["title"],
			"blog_category": category,
			"blogger": blogger,
			"content_type": "HTML",
			"content_html": text,
			"blog_intro": post["intro"],
			"meta_description": post["meta_description"],
			"meta_image": make_image_file(post["featured_image"]),
			"published_on": post["published_on"],
			"published": 1,
			"disable_comments": 1,
			"disable_likes": 1,
		}
	)
	post_doc.insert(ignore_permissions=True)
	# The workflow only lets a new post start at Draft, and this one is already live
	post_doc.db_set("workflow_state", "Published")


def make_redirect(post: dict) -> None:
	"""The post's old WordPress address moves to its new one, on the same domain."""
	route = frappe.db.get_value("Blog Post", {"title": post["title"]}, "route")
	settings = frappe.get_doc("Website Settings")
	if not route:
		return
	# A target without the leading slash would be read as a path below the old address
	target = f"/{route}"
	existing = [row for row in settings.route_redirects if row.source == post["wordpress_slug"]]
	if existing:
		if existing[0].target == target:
			return
		existing[0].target = target
	else:
		settings.append(
			"route_redirects",
			{"source": post["wordpress_slug"], "target": target, "redirect_http_status": 301},
		)
	settings.save(ignore_permissions=True)
