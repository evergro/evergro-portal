"""A guest's measured property, priced for a campaign, and the request that follows (spec 025)."""

import json

import frappe
from frappe import _
from frappe.utils import cint, escape_html, flt, getdate, now_datetime

from portal.services import (
	area_rates,
	lawn_shapes,
	lead_messages,
	offer_flow,
	offer_pricing,
	offer_property,
	offers,
	referral_signup,
	route_zones,
)
from portal.services.area_pricing import FREQUENCIES

MAX_ANSWERS = 20
MAX_TEXT = 60
LEAD_SOURCE = "Offer page"
FREE_FIRST_CUT = "Free first cut"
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


def get_quote(slug: str, answers: dict, shapes, pin: dict, frequency: str | None = None) -> dict:
	"""Everything the plan step shows. Areas are worked out here from the shapes, never taken from the browser.
	`frequency` is the visitor's own choice on the plan (Every week instead), over what the answers implied."""
	campaign = get_running_campaign(slug)
	answers = get_clean_answers(answers)
	service = check_service_area(pin.get("lat"), pin.get("lng"))
	if not service["isServed"]:
		return {"outcome": "waitlist", "packages": [], "addOns": [], "deals": []}
	areas = get_areas(shapes)
	effects = offer_flow.get_effects(campaign, answers)
	if frequency and frequency not in FREQUENCIES:
		frappe.throw(_("Choose weekly or fortnightly."), InvalidOfferRequest)
	if frequency and frequency != effects["frequency"]:
		effects = {**effects, "frequency": frequency, "isFrequencyChosen": True}
	frequency = effects["frequency"] or FREQUENCIES[0]
	packages = offer_pricing.get_packages(areas, frequency)
	add_ons = get_add_ons(effects["addOns"], areas)
	return {
		"outcome": "priced" if any(not package["isQuote"] for package in packages) else "quote",
		"weekday": service["weekday"],
		"frequency": frequency,
		"areas": {name.lower(): area for name, area in areas.items()},
		"packages": packages,
		"recommendation": get_recommendation(packages, areas, effects, add_ons),
		"upsells": get_upsells(packages, areas, frequency),
		"addOns": add_ons,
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


MAX_REASONS = 4


def get_recommendation(packages: list[dict], areas: dict, effects: dict, add_ons: list[dict]) -> dict:
	"""One package and why, from data only (spec 026 Decisions 6 and 7). Packages come cheapest first. The floor is the
	smallest package that prices everything drawn; each answer votes, and a vote for a package that adds nothing for
	this drawing is skipped; the larger of the floor and the fullest vote wins."""
	if not packages:
		return {"packageId": None, "reasons": []}
	ids = [package["id"] for package in packages]
	drawn = {measure for measure, area in areas.items() if flt(area) > 0}
	floor = get_floor(packages, drawn)
	votes = [
		ids.index(code)
		for code in effects["packages"]
		if code in ids and adds_something(ids, ids.index(code), drawn)
	]
	vote = max(votes, default=0)
	chosen = max(floor, vote)
	floor_reason = get_floor_reason(packages, floor, drawn, areas) if floor > vote else ""
	reasons = [floor_reason] if floor_reason else []
	reasons += get_answer_reasons(effects, ids[chosen], {add_on["id"] for add_on in add_ons})
	return {"packageId": ids[chosen], "reasons": reasons[:MAX_REASONS]}


def get_floor(packages: list[dict], drawn: set) -> int:
	"""The first package whose bundle prices every measure drawn, else the fullest."""
	for index, package in enumerate(packages):
		if drawn <= {line["measure"] for line in package["measures"]}:
			return index
	return len(packages) - 1


def adds_something(ids: list[str], index: int, drawn: set) -> bool:
	"""Whether the package gives this drawing more than the one below it. An item priced from an area nobody drew adds
	nothing (Standard without beds costs and does what Essential does)."""
	if index == 0:
		return True
	added = get_bundle_items(ids[index]) - get_bundle_items(ids[index - 1])
	measures = {}
	for row in area_rates.get_rate_rows():
		measures.setdefault(row["item"], set()).add(row["measure"])
	return any(item not in measures or measures[item] & drawn for item in added)


def get_bundle_items(package: str) -> set:
	return set(frappe.get_all("Product Bundle Item", filters={"parent": package}, pluck="item_code"))


def get_floor_reason(packages: list[dict], floor: int, drawn: set, areas: dict) -> str:
	below = {line["measure"] for line in packages[floor - 1]["measures"]} if floor else set()
	measure = next((measure for measure in MEASURE_NAMES.values() if measure in drawn - below), None)
	if not measure:
		return ""
	return _("You drew {0} m² of {1}, so {2} looks after them.").format(
		f"{flt(areas[measure]):,.0f}", _(measure).lower(), packages[floor]["label"]
	)


def get_answer_reasons(effects: dict, package: str, add_ons: set) -> list[str]:
	"""Reasons of the answers that shaped this plan, in question order. A vote that lost says nothing."""
	reasons = []
	for answer in effects["answers"]:
		effect, value = answer["effect"], answer["value"]
		applies = (
			(effect == "Suggest package" and value == package)
			or (effect == "Add add-on" and value in add_ons)
			or (effect == "Set frequency" and not effects.get("isFrequencyChosen"))
		)
		if applies and answer["reason"]:
			reasons.append(answer["reason"])
	return reasons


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


def get_add_ons(suggested: list[str], areas: dict) -> list[dict]:
	"""The clean-up follows the last-cut answer (spec 048 Decision 1): an answer that adds it makes it required, and
	without one it is not offered at all."""
	rows = []
	for add_on in offer_pricing.get_add_ons(areas):
		is_clean_up = add_on["id"] == offer_pricing.CLEAN_UP
		if is_clean_up and add_on["id"] not in suggested:
			continue
		rows.append({**add_on, "isSuggested": add_on["id"] in suggested, "isRequired": is_clean_up})
	return rows


def get_deals(campaign: str, answers: dict) -> list[dict]:
	"""The deals the answers earn. A referral Campaign's free first cut is lost with a clean-up (spec 032 Decision 5),
	so the plan can say so the moment the visitor picks one."""
	is_referral = frappe.db.get_value("Campaign", campaign, "custom_reward_type") == offers.REFERRAL_DISCOUNT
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
			"isLostWithCleanUp": is_referral and row.deal_type == FREE_FIRST_CUT,
		}
		for row in rows
		if not row.requires_answer or is_answered(row.requires_answer, answers)
	]


def get_kept_deals(deals: list[dict], once_off: list[str]) -> list[dict]:
	"""The deals a sign-up keeps: one lost with a clean-up goes when a once-off add-on was chosen."""
	return [deal for deal in deals if not (deal.get("isLostWithCleanUp") and once_off)]


def is_answered(requirement: str, answers: dict) -> bool:
	question, _separator, answer = requirement.partition(":")
	return answers.get(question) == answer


def submit_request(slug: str, details: dict, selection: dict) -> dict:
	"""A lead for the office with the whole selection in a note and the property as an Address. The price is worked
	out again here. A pin outside every zone is waitlisted: no package and no terms, since nothing is bought (spec 027)."""
	if not cint(details.get("consent")):
		frappe.throw(_("Please tick the box so we may contact you."), InvalidOfferRequest)
	if not frappe.db.exists("DocType", "CRM Lead"):
		frappe.throw(_("We cannot take your details right now. Please phone us."))
	pin = selection.get("pin") or {}
	is_waitlist = not check_service_area(pin.get("lat"), pin.get("lng"))["isServed"]
	if not is_waitlist:
		assert_terms_accepted(slug, selection)
	friend = referral_signup.get_valid_details(
		{
			**details,
			"city": details.get("city") or "",
			"postal_code": details.get("postal_code") or "",
			"frequency": selection.get("frequency") or "Weekly",
		}
	)
	quote = get_waitlist_quote(slug, selection) if is_waitlist else get_selection_quote(slug, selection)
	lead = referral_signup.find_lead(friend) or referral_signup.make_lead(friend, LEAD_SOURCE)
	has_joined = offer_property.set_waitlist_status(lead) if is_waitlist else False
	referral_signup.add_lead_referral(selection.get("ref"), slug, lead, friend)
	offer_property.save_property(lead, friend, selection)
	if not is_waitlist:
		add_terms_note(lead, slug, selection)
	birthday = None if is_waitlist else details.get("birthday")
	referral_signup.add_note(
		lead, _("Offer: {0}").format(slug), get_note(slug, friend, selection, quote, birthday)
	)
	if is_waitlist:
		# After the property is saved, so the neighbour count in the message includes this lead
		if has_joined:
			lead_messages.send_waitlist_joined(lead)
		return {"outcome": "waitlist", "suburb": friend["suburb"]}
	lead_messages.send_enquiry_received(lead)
	return {"outcome": quote["outcome"]}


def get_selection_quote(slug: str, selection: dict) -> dict:
	return get_quote(
		slug,
		selection.get("answers") or {},
		selection.get("shapes"),
		selection.get("pin") or {},
		selection.get("frequency") or None,
	)


def get_waitlist_quote(slug: str, selection: dict) -> dict:
	"""No price for a place we do not serve, but the areas go in the note, for demand by area."""
	get_running_campaign(slug)
	areas = get_areas(selection.get("shapes"))
	return {
		"outcome": "waitlist",
		"packages": [],
		"areas": {name.lower(): area for name, area in areas.items()},
	}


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
