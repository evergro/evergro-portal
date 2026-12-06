"""Addresses that never had a page here answer 404 in our own branded page (spec 059).

Frappe reads `/tag/lawn` as the print view of a doctype called Tag, which ends in a server error, and `/blog/<unknown>` as
a blog category that is "not permitted", which ends in 403. Both are plain not-found."""

import frappe
from frappe.website.page_renderers.template_page import TemplatePage

NOT_FOUND_PAGE = "404"
# WordPress archive addresses (tag, author, category) that have no page on this site
MISSING_PREFIXES = ("tag", "author", "category")


class MissingRenderer(TemplatePage):
	def __init__(self, path, http_status_code=None):
		request = getattr(frappe.local, "request", None)
		self.requested_route = (request.path if request else path).strip("/")
		super().__init__(NOT_FOUND_PAGE, 404)

	def can_render(self):
		parts = self.requested_route.split("/")
		if parts[0] in MISSING_PREFIXES:
			return True
		return (
			len(parts) == 2
			and parts[0] == "blog"
			and not frappe.db.exists("Blog Category", {"route": self.requested_route, "published": 1})
		)
