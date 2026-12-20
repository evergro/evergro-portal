"""The numbers and names the Privacy policy and the Terms quote, read from the settings that run the system (spec 058), so
the page cannot say 7 days while the job counts 10."""

import frappe
from frappe.utils import cint, flt

SETTINGS = "Evergro Portal Settings"
# Bump this in the same commit as any change to the wording of either page
POLICY_LAST_UPDATED = "17 December 2026"


def get_policy_values() -> dict:
	settings = frappe.get_cached_doc(SETTINGS)
	return {
		"last_updated": POLICY_LAST_UPDATED,
		"officer_name": settings.information_officer_name,
		"officer_email": settings.information_officer_email,
		"deposit_percent": flt(settings.quote_deposit_percent),
		"deposit_threshold": flt(settings.quote_deposit_threshold),
		"prepay_percent": flt(settings.prepay_discount_percent),
		"prepay_minimum": flt(settings.prepay_discount_minimum),
		"prepay_days": cint(settings.prepay_unpaid_days),
		"reschedule_hours": cint(settings.reschedule_cut_off_hours),
	}
