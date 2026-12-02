import frappe

from portal.services.referral_signup import get_referral_redirect

no_cache = 1


def get_context(context):
	"""A shared referral link opens the referral offer, step by step (spec 032 Decision 1). The route stays so every link
	already shared keeps working."""
	frappe.local.flags.redirect_location = get_referral_redirect(frappe.form_dict.get("code"))
	raise frappe.Redirect(302)
