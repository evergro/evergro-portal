import frappe
from frappe.rate_limiter import rate_limit

from portal.services import offer_flow, offer_quote, offer_sign_up, offers, property_location, support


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


# The next three are public by design: a guest on a campaign's page checks their area, sees prices and asks us to call
@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=60)
def check_service_area(latitude: float, longitude: float):
	return offer_quote.check_service_area(latitude, longitude)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=60)
def get_offer_quote(
	slug: str, answers, shapes, latitude: float, longitude: float, frequency: str | None = None
):
	return offer_quote.get_quote(slug, answers, shapes, {"lat": latitude, "lng": longitude}, frequency)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=3600)
def submit_offer_request(slug: str, details, selection):
	details = frappe.parse_json(details)
	selection = frappe.parse_json(selection)
	return offer_quote.submit_request(slug, details, selection)


# Sign-up is public by design: a guest with a price becomes a customer (spec 029). The new user is logged in last,
# after every record is made, so the card page runs as the customer
@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=3, seconds=300)
def start_subscription(slug: str, details, selection):
	result = offer_sign_up.start_subscription(slug, frappe.parse_json(details), frappe.parse_json(selection))
	frappe.local.login_manager.login_as(result["user"])
	return {
		key: result[key]
		for key in ("redirect", "firstVisit", "packageName", "frequency", "perMonth", "onceOff")
	}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=60)
def get_open_days(slug: str, latitude: float, longitude: float):
	return offer_sign_up.get_open_days(slug, {"lat": latitude, "lng": longitude})


# The measure step needs the map key as a guest. The key is restricted to the site's domains in Google Cloud
@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=30, seconds=60)
def get_offer_map_key():
	return property_location.get_map_config()
