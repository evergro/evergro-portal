import frappe
from frappe.rate_limiter import rate_limit

from portal.services import (
	contact_form,
	google_rating,
	offer_flow,
	offer_quote,
	offer_sign_up,
	offers,
	prepay_balance,
	property_location,
	quote_accept,
	quote_decline,
	quote_link,
	resume_link,
	support,
)

# An offer's address is a 40 character token or a short name (spec 025); anything longer is no offer of ours
MAX_SLUG = 80


def check_slug(slug) -> str:
	if not isinstance(slug, str) or len(slug) > MAX_SLUG:
		frappe.throw(frappe._("This offer has ended."), offer_quote.InvalidOfferRequest)
	return slug


# Guests see these numbers on the promo pages, so the method is public by design
@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=30, seconds=60)
def get_public_support():
	return support.get_support()


# The offer page is public by design (spec 024)
@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=30, seconds=60)
def get_offer(slug: str, ref: str | None = None):
	slug = check_slug(slug)
	return offers.get_offer(slug, ref)


# A campaign's questions are public by design, like its offer page (spec 025)
@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=30, seconds=60)
def get_offer_flow(slug: str):
	slug = check_slug(slug)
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
	slug = check_slug(slug)
	return offer_quote.get_quote(slug, answers, shapes, {"lat": latitude, "lng": longitude}, frequency)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=3600)
def submit_offer_request(slug: str, details, selection):
	slug = check_slug(slug)
	details = frappe.parse_json(details)
	selection = frappe.parse_json(selection)
	if not isinstance(details, dict) or not isinstance(selection, dict):
		frappe.throw(frappe._("We could not read your details."), offer_quote.InvalidOfferRequest)
	return offer_quote.submit_request(slug, details, selection)


# Sign-up is public by design: a guest with a price becomes a customer (spec 029). The new user is logged in last,
# after every record is made, so the card page runs as the customer
@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=3, seconds=300)
def start_subscription(slug: str, details, selection):
	slug = check_slug(slug)
	result = offer_sign_up.start_subscription(slug, frappe.parse_json(details), frappe.parse_json(selection))
	frappe.local.login_manager.login_as(result["user"])
	return {
		key: result[key]
		for key in (
			"redirect",
			"firstVisit",
			"packageName",
			"frequency",
			"perMonth",
			"onceOff",
			"onceOffTotal",
			"payment",
			"invoice",
			"amountNow",
		)
	}


# The amounts of each way to pay are public like the offer's prices (spec 043)
@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=60)
def get_payment_choices(slug: str, selection):
	slug = check_slug(slug)
	return offer_sign_up.get_payment_choices(slug, frappe.parse_json(selection))


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=60)
def get_open_days(slug: str, latitude: float, longitude: float):
	slug = check_slug(slug)
	return offer_sign_up.get_open_days(slug, {"lat": latitude, "lng": longitude})


# The measure step needs the map key as a guest. The key is restricted to the site's domains in Google Cloud
@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=30, seconds=60)
def get_offer_map_key():
	return property_location.get_map_config()


# A quote link is public by design: the Document Share Key in the link is the only proof, checked on every call (spec 035)
@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=30, seconds=60)
def get_shared_quote(name: str, key: str):
	return quote_link.get_shared_quote(name, key)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=300)
def accept_shared_quote(
	name: str,
	key: str,
	accepted_by: str,
	optional_lines=None,
	terms_version: str | None = None,
	payment: str = "deposit",
	choices=None,
):
	lines = frappe.parse_json(optional_lines) or []
	return quote_accept.accept(
		name, key, accepted_by, lines, terms_version, payment, frappe.parse_json(choices) or None
	)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=300)
def pay_shared_quote(name: str, key: str):
	return prepay_balance.pay(quote_link.get_valid_quotation(name, key).name)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=300)
def decline_shared_quote(name: str, key: str, reason: str, note: str | None = None):
	quote_decline.decline(quote_link.get_valid_quotation(name, key), reason, note)
	return quote_link.get_shared_quote(name, key)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=300)
def reopen_shared_quote(name: str, key: str):
	quote_decline.reopen(quote_link.get_valid_quotation(name, key))
	return quote_link.get_shared_quote(name, key)


# Evergro's Google rating is public by design (spec 039); from the cache only, so a guest never makes us call Google
@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=30, seconds=60)
def get_google_rating():
	return google_rating.get_rating()


# The website's contact form: guests write to us, so the method is public by design
@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=3600)
def submit_contact_message(name: str, phone: str, email: str, message: str, consent: int, website: str = ""):
	return contact_form.submit_message(
		{
			"name": name,
			"phone": phone,
			"email": email,
			"message": message,
			"consent": consent,
			"website": website,
		}
	)


# The person's details come only with the one-time link from the Area Opened message (spec 061 Phase 4)
@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=300)
def resume_offer(token: str):
	return resume_link.get_prefill(token)
