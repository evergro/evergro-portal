"""What a crawler reads on `/offer/<campaign>` (spec 059).

The offer page is a single page app, so its head and its first text come from here, on the server, built from the
Campaign. Only the landing page of a running offer for new customers ranks. Its steps and a members-only offer do not,
and the steps name the landing page as their canonical address."""

import frappe
from frappe import _
from frappe.utils import format_date, get_url

from portal.services import offers
from portal.website import titles

OFFER_ROUTE = "offer"
PORTAL_TITLE = "Customer Portal"
MEMBERS_TITLE = "Offers for Evergro Customers"
MEMBERS_DESCRIPTION = "A special offer for people who already use Evergro Landscapers. Log in to the customer portal to see what is waiting for you and to claim it before it ends."


def get_slug(path: str) -> tuple[str | None, bool]:
	"""The offer address asked for, and whether it is the landing page itself rather than one of its steps."""
	parts = path.strip("/").split("/")
	if len(parts) < 2 or parts[0] != OFFER_ROUTE:
		return None, False
	return parts[1], len(parts) == 2


def get_description(offer: dict) -> str:
	text = f"{offer['headline']}. {offer['offerText']}".strip()
	if offer.get("endsOn"):
		text = f"{text} Ends {format_date(offer['endsOn'], 'd MMMM yyyy')}."
	return titles.build_description(text)


def get_service_data(offer: dict, description: str, url: str) -> dict:
	"""Only what the Campaign says. No price is stated, because the price depends on the lawn."""
	data = {
		"@context": "https://schema.org",
		"@type": "Service",
		"name": offer["headline"],
		"description": description,
		"url": url,
		"image": offer.get("heroImage") and get_url(offer["heroImage"]),
		"provider": {"@id": get_url("/#business")},
		"offers": {
			"@type": "Offer",
			"name": offer.get("rewardLabel") or offer["headline"],
			"description": offer.get("offerText") or None,
			"url": url,
			"validThrough": offer.get("endsOn"),
		},
	}
	data["offers"] = {key: value for key, value in data["offers"].items() if value}
	return {key: value for key, value in data.items() if value}


def get_fallback_html(offer: dict, description: str) -> str:
	"""Shown to a reader that does not run scripts. The app replaces it when it starts."""
	heading = frappe.utils.escape_html(offer["headline"])
	link = frappe.utils.escape_html(offer.get("callToAction") or _("Get my price"))
	return f"<noscript><h1>{heading}</h1><p>{frappe.utils.escape_html(offer.get('offerText') or description)}</p><p>{link}</p></noscript>"


def get_context(path: str) -> dict:
	"""Page values for `/portal/...` and `/offer/...` that the head builder reads."""
	slug, is_landing = get_slug(path)
	if not slug:
		return {"title": PORTAL_TITLE, "description": titles.build_description(None)}
	offer = offers.get_offer(slug)
	canonical_path = f"/{OFFER_ROUTE}/{slug}"
	if not offer["isActive"] or offer.get("isMembersOnly"):
		return {
			"title": MEMBERS_TITLE,
			"description": MEMBERS_DESCRIPTION,
			"canonical_path": canonical_path,
			"no_index": True,
		}
	description = get_description(offer)
	context = {
		"title": offer["headline"],
		"description": description,
		"canonical_path": canonical_path,
		"og_image": offer.get("heroImage"),
		"no_index": not is_landing,
	}
	if is_landing:
		context["structured_data"] = [get_service_data(offer, description, get_url(canonical_path))]
		context["fallback_html"] = get_fallback_html(offer, description)
	return context
