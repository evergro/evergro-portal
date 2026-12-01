import frappe
from frappe.rate_limiter import rate_limit

from portal.services import referral_signup


# Public by design: a friend with no login opens the shared link and sends their details
@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=3600)
def submit_referral(code: str, name: str, phone: str, email: str, address: str, suburb: str, frequency: str):
	referral_signup.submit_referral(
		code,
		{
			"name": name,
			"phone": phone,
			"email": email,
			"address": address,
			"suburb": suburb,
			"frequency": frequency,
		},
	)
