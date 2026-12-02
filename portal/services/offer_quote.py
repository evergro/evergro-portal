"""A guest's measured property, priced for a campaign, and the request that follows (spec 025)."""

import json

import frappe
from frappe import _
from frappe.utils import cint, escape_html, flt, getdate, now_datetime

from portal.services import (
	lawn_shapes,
	offer_flow,
	offer_pricing,
	offers,
	referral_signup,
	route_zones,
)
from portal.services.area_pricing import FREQUENCIES

MAX_ANSWERS = 20
MAX_TEXT = 60
LEAD_SOURCE = "Offer page"
CONSENT_TEXT = "I agree that Evergro may contact me about this offer and keep my details for that."
MEASURE_NAMES = {"grass": "Lawn", "paving": "Paving", "beds": "Garden beds"}


class InvalidOfferRequest(frappe.ValidationError):
	pass


def check_service_area(latitude: float, longitude: float) -> dict:
	"""Whether the pin is inside an active Route Zone, and the weekday the crew works there."""
	if not -90 <= flt(latitude) <= 90 or not -180 <= flt(longitude) <= 180:
		frappe.throw(_("That is not a place on the map."), InvalidOfferRequest)
	zone = route_zones.get_zone_for_point(flt(latitude), flt(longitude))
	return {
		"isServed": bool(zone),
		"weekday": frappe.db.get_value("Route Zone", zone, "weekday") if zone else None,
	}


def get_quote(slug: str, answers: dict, shapes, pin: dict) -> dict:
	"""Everything the plan step shows. Areas are worked out here from the shapes, never taken from the browser."""
	campaign = get_running_campaign(slug)
	answers = get_clean_answers(answers)
	service = check_service_area(pin.get("lat"), pin.get("lng"))
	if not service["isServed"]:
		return {"outcome": "waitlist", "packages": [], "addOns": [], "deals": []}
	areas = get_areas(shapes)
	effects = offer_flow.get_effects(campaign, answers)
	frequency = effects["frequency"] or FREQUENCIES[0]
	packages = offer_pricing.get_packages(areas, frequency)
	return {
		"outcome": "priced" if any(not package["isQuote"] for package in packages) else "quote",
		"weekday": service["weekday"],
		"frequency": frequency,
		"areas": {name.lower(): area for name, area in areas.items()},
		"packages": packages,
		"recommendedId": get_recommended_id(packages, effects["packages"]),
		"reasons": effects["reasons"],
		"upsells": get_upsells(packages, areas, frequency),
		"addOns": get_add_ons(effects["addOns"]),
		"deals": get_deals(campaign, answers),
	}


def get_running_campaign(slug: str) -> str:
	name = offer_flow.get_campaign_name(slug)
	offer = offers.get_offer(slug)
	if not name or not offer["isActive"] or offer.get("isMembersOnly"):
		frappe.throw(_("This offer has ended."), InvalidOfferRequest)
	return name


def get_clean_answers(answers) -> dict:
	answers = json.loads(answers) if isinstance(answers, str) else answers
	if not isinstance(answers, dict) or len(answers) > MAX_ANSWERS:
		frappe.throw(_("We could not read your answers."), InvalidOfferRequest)
	if any(not isinstance(key, str) or not isinstance(value, str) for key, value in answers.items()):
		frappe.throw(_("We could not read your answers."), InvalidOfferRequest)
	return {key[:MAX_TEXT]: value[:MAX_TEXT] for key, value in answers.items()}


def get_areas(shapes) -> dict:
	valid = lawn_shapes.get_valid_shapes(shapes)
	totals = lawn_shapes.get_totals(valid)
	lawn_shapes.assert_within_limit(totals)
	if totals["grass"] <= 0:
		frappe.throw(_("Draw your lawn on the map first."), InvalidOfferRequest)
	return {name: totals[kind] for kind, name in MEASURE_NAMES.items()}


def get_recommended_id(packages: list[dict], suggested: list[str]) -> str | None:
	"""The fullest package any answer suggested. Packages come in order from the smallest."""
	ids = [package["id"] for package in packages]
	picked = [ids.index(code) for code in suggested if code in ids]
	return ids[max(picked)] if picked else (ids[0] if ids else None)


def get_upsells(packages: list[dict], areas: dict, frequency: str) -> dict:
	"""GreenCare for a package without it, and the same package every week when the visitor chose fortnightly."""
	greencare = {
		package["id"]: package["monthlyExtra"] for package in packages if not package["hasMonthlyExtra"]
	}
	premium = next((package for package in packages if package["hasMonthlyExtra"]), None)
	extra = premium["monthlyExtra"] if premium and not premium["isQuote"] else None
	weekly = {}
	if frequency == "Fortnightly":
		weekly = {
			package["id"]: package["perMonth"] for package in offer_pricing.get_packages(areas, "Weekly")
		}
	return {"greenCarePerMonth": extra, "greenCarePackages": list(greencare), "weeklyPerMonth": weekly}


def get_add_ons(suggested: list[str]) -> list[dict]:
	return [{**add_on, "isSuggested": add_on["id"] in suggested} for add_on in offer_pricing.get_add_ons()]


def get_deals(campaign: str, answers: dict) -> list[dict]:
	rows = frappe.get_all(
		"Campaign Deal",
		filters={"parent": campaign, "parenttype": "Campaign"},
		fields=["deal_type", "label", "value", "item", "coupon_code", "package", "requires_answer"],
		order_by="idx",
	)
	return [
		{
			"type": row.deal_type,
			"label": row.label,
			"value": row.value or None,
			"item": row.item,
			"couponCode": row.coupon_code,
			"package": row.package,
		}
		for row in rows
		if not row.requires_answer or is_answered(row.requires_answer, answers)
	]


def is_answered(requirement: str, answers: dict) -> bool:
	question, _separator, answer = requirement.partition(":")
	return answers.get(question) == answer


def submit_request(slug: str, details: dict, selection: dict) -> dict:
	"""A lead for the office with the whole selection in a note. The price is worked out again here."""
	if not cint(details.get("consent")):
		frappe.throw(_("Please tick the box so we may contact you."), InvalidOfferRequest)
	if not frappe.db.exists("DocType", "CRM Lead"):
		frappe.throw(_("We cannot take your details right now. Please phone us."))
	assert_terms_accepted(slug, selection)
	friend = referral_signup.get_valid_details(
		{
			**details,
			"city": details.get("city") or "",
			"postal_code": details.get("postal_code") or "",
			"frequency": selection.get("frequency") or "Weekly",
		}
	)
	quote = get_quote(
		slug, selection.get("answers") or {}, selection.get("shapes"), selection.get("pin") or {}
	)
	lead = referral_signup.find_lead(friend) or referral_signup.make_lead(friend, LEAD_SOURCE)
	add_terms_note(lead, slug, selection)
	referral_signup.add_note(
		lead, _("Offer: {0}").format(slug), get_note(slug, friend, selection, quote, details.get("birthday"))
	)
	return {"outcome": quote["outcome"]}


def get_note(slug: str, friend: dict, selection: dict, quote: dict, birthday: str | None = None) -> str:
	package = next((row for row in quote["packages"] if row["id"] == selection.get("package")), None)
	lines = [
		f"Offer: {slug}",
		f"Outcome: {quote['outcome']}",
		get_address_line(friend),
		get_answer_lines(slug, selection),
		f"Pin: {selection['pin'].get('lat')}, {selection['pin'].get('lng')}" if selection.get("pin") else "",
		f"Areas m2: {quote.get('areas', 'not worked out')}",
		get_package_line(package),
		f"Add-ons: {', '.join(selection.get('add_ons') or []) or 'none'}",
		get_birthday_line(birthday),
		f"Consent given {now_datetime():%Y-%m-%d %H:%M}: {CONSENT_TEXT}",
	]
	return "".join(f"<p>{escape_html(str(line))}</p>" for line in lines if line)


def get_address_line(friend: dict) -> str:
	place = ", ".join(part for part in (friend["address"], friend["suburb"], friend.get("city")) if part)
	return f"Address: {place} {friend.get('postal_code') or ''}".strip()


def get_answer_lines(slug: str, selection: dict) -> str:
	"""What the visitor told us, in their own words, so the crew and the office read the same story."""
	answers = get_clean_answers(selection.get("answers") or {})
	lines = []
	for question in offer_flow.get_questions(offer_flow.get_campaign_name(slug)):
		picked = next(
			(row for row in question["answers"] if row["key"] == answers.get(question["key"])), None
		)
		if picked:
			lines.append(f"{question['title']} {picked['label']}")
	return "; ".join(lines) and "Answers: " + "; ".join(lines)


def get_package_line(package: dict | None) -> str:
	if not package:
		return "Package: none chosen"
	price = f"R{package['perMonth']:,.2f} a month" if package["perMonth"] else "price on request"
	return f"Package: {package['name']}, {package['frequency']}, {price}"


def get_birthday_line(birthday: str | None) -> str:
	"""Only the month is kept (POPIA: the least that serves the birthday-month benefit)."""
	try:
		return f"Birthday month: {getdate(birthday):%B}" if birthday else ""
	except Exception:
		return ""


def get_current_terms(slug: str) -> tuple[str, str | None]:
	html = frappe.db.get_value("Campaign", offers.find_campaign_name(slug), "custom_terms")
	return offers.get_terms(html), offers.get_terms_version(html)


def assert_terms_accepted(slug: str, selection: dict) -> None:
	"""A campaign with terms needs the visitor to accept the version on screen now, so an old tab cannot accept new words."""
	terms, version = get_current_terms(slug)
	if terms and selection.get("terms_version") != version:
		frappe.throw(_("Please read and accept the terms."), InvalidOfferRequest)


def add_terms_note(lead: str, slug: str, selection: dict) -> None:
	"""One more note for every acceptance, with the version, the date and the words. Earlier ones are never changed."""
	terms, version = get_current_terms(slug)
	if terms:
		referral_signup.add_note(
			lead, _("Terms accepted: {0}").format(version), f"<p>{now_datetime():%Y-%m-%d %H:%M}</p>{terms}"
		)
