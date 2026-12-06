import frappe

from portal.routing import get_dashboard_url

no_cache = 1


def get_context(context):
	if frappe.session.user != "Guest":
		frappe.local.flags.redirect_location = get_dashboard_url(frappe.session.user)
		raise frappe.Redirect

	context.title = "Customer Portal Login"
	context.description = "Log in to the Evergro customer portal to see when the crew visits, pay your invoices, manage your card and keep your details up to date. Lawn care in Gauteng."
