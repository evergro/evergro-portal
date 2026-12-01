import frappe

from portal.services.referral_signup import get_referrer_first_name

no_cache = 1


def get_context(context):
	context.title = "You are invited | Evergro Landscapers"
	context.referrer_first_name = get_referrer_first_name(frappe.form_dict.get("code"))
	context.code = frappe.form_dict.get("code") or ""
