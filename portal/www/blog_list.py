import frappe

from portal.website import blog

no_cache = 1
BLOG_HEADING = "Lawn care and garden tips"
BLOG_TITLE = "Lawn Care and Garden Tips for Gauteng"
CATEGORY_DESCRIPTION = "{category} articles and advice from our team in Heidelberg and across Gauteng."
BLOG_DESCRIPTION = "Lawn care and garden advice from our team in Heidelberg and across Gauteng. Read our latest tips for a greener lawn, then get a free estimate for your garden."


def get_context(context):
	route = frappe.local.request.path.strip("/")
	if route != blog.BLOG_ROUTE and not blog.is_published_category_route(route):
		# Only the blog's own addresses show this page; Frappe finds it by name too
		raise frappe.DoesNotExistError
	category = blog.get_category(route)
	settings = frappe.get_cached_doc("Blog Settings")
	page = blog.get_current_page()
	context.heading = category.title if category else BLOG_HEADING
	context.intro = (category.description if category else settings.blog_introduction) or ""
	specific = f"{category.title} Articles and Advice" if category else BLOG_TITLE
	context.title = f"{specific} - Page {page}" if page > 1 else specific
	context.description = BLOG_DESCRIPTION
	if category:
		context.description = category.description or CATEGORY_DESCRIPTION.format(category=category.title)
	context.current_route = route
	context.categories = blog.get_categories()
	context.update(blog.get_posts_page(category, blog.get_current_page()))
	if context.page > 1 and not context.posts:
		raise frappe.DoesNotExistError
