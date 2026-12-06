"""The blog list at `/blog` and `/blog/<category>`, with real pages (`?page=2`) instead of Frappe's "Load more" button.

Frappe's list loads more posts with JavaScript, which a crawler does not run, so with about ten posts a week the older
posts would have no link to them. A post itself is still Frappe's own page at `/blog/<category>/<slug>` (spec 058)."""

import frappe
from frappe.utils import cint
from frappe.website.page_renderers.template_page import TemplatePage

LIST_PAGE = "blog_list"
BLOG_ROUTE = "blog"
PAGE_SIZE = 12
POST_FIELDS = [
	"name",
	"title",
	"route",
	"blog_intro",
	"meta_image",
	"published_on",
	"read_time",
	"blog_category",
	"blogger",
]


class BlogListRenderer(TemplatePage):
	def __init__(self, path, http_status_code=None):
		# Frappe's own route rule turns /blog into the endpoint "Blog Post", so the address asked for is read from the request
		request = getattr(frappe.local, "request", None)
		self.requested_route = (request.path if request else path).strip("/")
		super().__init__(LIST_PAGE, http_status_code)

	def can_render(self):
		return self.requested_route == BLOG_ROUTE or is_published_category_route(self.requested_route)


def is_published_category_route(route: str) -> bool:
	return route.startswith(f"{BLOG_ROUTE}/") and bool(
		frappe.db.exists("Blog Category", {"route": route, "published": 1})
	)


def get_current_page() -> int:
	return max(cint(frappe.form_dict.get("page")), 1)


def get_category(route: str) -> dict | None:
	if route == BLOG_ROUTE:
		return None
	return frappe.db.get_value(
		"Blog Category", {"route": route}, ["name", "title", "description", "route"], as_dict=True
	)


def get_posts_page(category: dict | None, page: int) -> dict:
	filters = {"published": 1}
	if category:
		filters["blog_category"] = category.name
	total = frappe.db.count("Blog Post", filters)
	posts = frappe.get_all(
		"Blog Post",
		filters=filters,
		fields=POST_FIELDS,
		order_by="published_on desc, creation desc",
		start=(page - 1) * PAGE_SIZE,
		page_length=PAGE_SIZE,
	)
	add_labels(posts)
	return {"posts": posts, "page": page, "page_count": max(-(-total // PAGE_SIZE), 1), "total": total}


def get_latest_posts(limit: int, exclude_route: str) -> list:
	posts = frappe.get_all(
		"Blog Post",
		filters={"published": 1, "route": ["!=", exclude_route]},
		fields=POST_FIELDS,
		order_by="published_on desc, creation desc",
		page_length=limit,
	)
	add_labels(posts)
	return posts


def add_labels(posts: list) -> None:
	category_titles = dict(
		frappe.get_all("Blog Category", fields=["name", "title"], order_by="title", as_list=True)
	)
	for post in posts:
		post.category_title = category_titles.get(post.blog_category)
		post.published_label = frappe.utils.format_date(post.published_on, "d MMMM yyyy")


def get_categories() -> list:
	return frappe.get_all(
		"Blog Category", filters={"published": 1}, fields=["title", "route"], order_by="title"
	)
