import frappe
from frappe.rate_limiter import rate_limit

from portal.services import offer_flow, offers, support


# Guests see these numbers on the promo pages, so the method is public by design
@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=30, seconds=60)
def get_public_support():
	return support.get_support()


# The offer page is public by design (spec 024)
@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=30, seconds=60)
def get_offer(slug: str):
	return offers.get_offer(slug)


# A campaign's questions are public by design, like its offer page (spec 025)
@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=30, seconds=60)
def get_offer_flow(slug: str):
	return offer_flow.get_flow(slug)
