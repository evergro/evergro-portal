import frappe
from frappe.rate_limiter import rate_limit

from portal.services import support


# Guests see these numbers on the promo pages, so the method is public by design
@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=30, seconds=60)
def get_public_support():
	return support.get_support()
