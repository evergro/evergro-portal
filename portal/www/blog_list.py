import frappe
from frappe import _

from portal.website import blog

no_cache = 1


def get_context(context):
	route = frappe.local.request.path.strip("/")
	if route != blog.BLOG_ROUTE and not blog.is_published_category_route(route):
		# Only the blog's own addresses show this page; Frappe finds it by name too
		raise frappe.DoesNotExistError
	category = blog.get_category(route)
	settings = frappe.get_cached_doc("Blog Settings")
	context.heading = category.title if category else settings.blog_title or _("Blog")
	context.intro = (category.description if category else settings.blog_introduction) or ""
	context.title = f"{context.heading} | Evergro Landscapers"
	context.description = context.intro or "Lawn care and garden advice from Evergro Landscapers in Gauteng."
	context.current_route = route
	context.categories = blog.get_categories()
	context.update(blog.get_posts_page(category, blog.get_current_page()))
	if context.page > 1 and not context.posts:
		raise frappe.DoesNotExistError
