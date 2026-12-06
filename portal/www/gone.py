import frappe

from portal.website.gone import GONE_ROUTES


def get_context(context):
	if frappe.local.request.path.strip("/") not in GONE_ROUTES:
		# Only the removed addresses show this page; Frappe finds it by name too
		raise frappe.DoesNotExistError
	context.title = "Page removed | Evergro Landscapers"
	context.description = "This page has been removed."
	context.no_cache = 1
	context.no_index = 1
	context.is_error_page = True
