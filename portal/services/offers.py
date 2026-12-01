"""The public offer page of a Campaign (spec 024)."""

import hashlib
import secrets

import frappe
from frappe import _
from frappe.utils import fmt_money, getdate, nowdate
from frappe.utils.html_utils import clean_html

FIELDS = (
	"name",
	"campaign_name",
	"custom_slug",
	"custom_audience",
	"custom_start_date",
	"custom_end_date",
	"custom_headline",
	"custom_offer_text",
	"custom_hero_image",
	"custom_call_to_action",
	"custom_terms",
	"custom_reward_type",
	"custom_reward_value",
	"custom_referral_percent",
)


# The neutral flow behind "Get your price without the offer": a Campaign with the same questions and no deals
EXISTING_CLIENTS = "Existing clients"
STANDARD_SLUG = "standard"
STANDARD_NAME = "Standard prices"


def find_campaign_name(slug: str) -> str | None:
	"""The Campaign behind a page address. The reserved address `standard` is the one with no deals."""
	slug = (slug or "").strip()
	if slug == STANDARD_SLUG:
		return frappe.db.get_value("Campaign", {"campaign_name": STANDARD_NAME}, "name")
	return frappe.db.get_value("Campaign", {"custom_slug": slug}, "name") if slug else None


def get_offer(slug: str) -> dict:
	"""An unknown, ended or future offer all answer the same, so guests learn nothing about drafts."""
	slug = (slug or "").strip()
	name = find_campaign_name(slug)
	campaign = frappe.db.get_value("Campaign", name, FIELDS, as_dict=True) if name else None
	if not campaign or not is_running(campaign):
		return {"slug": slug, "isActive": False}
	if campaign.custom_audience == EXISTING_CLIENTS:
		# Only the fact that it is for members: a guest learns nothing else (no name, text or reward)
		return {"slug": slug, "isActive": True, "isMembersOnly": True}
	return {
		"slug": slug,
		"isActive": True,
		"name": campaign.campaign_name or campaign.name,
		"headline": campaign.custom_headline or campaign.campaign_name or campaign.name,
		"offerText": campaign.custom_offer_text or "",
		"heroImage": get_public_image(campaign.custom_hero_image),
		"callToAction": campaign.custom_call_to_action or _("Get my price"),
		"terms": get_terms(campaign.custom_terms),
		"termsVersion": get_terms_version(campaign.custom_terms),
		"rewardLabel": get_campaign_reward_label(campaign),
		"packages": get_packages(),
		"endsOn": str(campaign.custom_end_date) if campaign.custom_end_date else None,
	}


def get_packages() -> list[dict]:
	"""The packages in the order they climb, so the page shows what every plan holds before any price."""
	from portal.services.offer_pricing import get_package_items

	return [{"name": row.item_name, "summary": row.description or ""} for row in get_package_items()]


def is_running(campaign) -> bool:
	today = getdate(nowdate())
	if campaign.custom_start_date and getdate(campaign.custom_start_date) > today:
		return False
	return not campaign.custom_end_date or getdate(campaign.custom_end_date) >= today


def get_public_image(url: str | None) -> str | None:
	return url if url and not url.startswith("/private/") else None


REFERRAL_DISCOUNT = "Referral discount"


def get_campaign_reward_label(campaign) -> str | None:
	"""A referral campaign's reward is its percent per friend, the others use the reward value."""
	if campaign.custom_reward_type == REFERRAL_DISCOUNT:
		return get_reward_label(REFERRAL_DISCOUNT, campaign.custom_referral_percent)
	return get_reward_label(campaign.custom_reward_type, campaign.custom_reward_value)


def get_reward_label(reward_type: str | None, value: float | None) -> str | None:
	if reward_type == "Discount %" and value:
		return _("{0}% off").format(f"{value:g}")
	if reward_type == "Fixed price" and value:
		return _("{0} a visit").format(fmt_money(value, precision=0, currency="ZAR"))
	if reward_type == REFERRAL_DISCOUNT and value:
		return _("{0}% off for every friend who joins").format(f"{value:g}")
	if reward_type == "Free first cut":
		return _("First cut free")
	if reward_type == "Customer group":
		return _("Member prices")
	return None


def generate_slug() -> str:
	"""A long random address, so nobody can guess an offer's page from its name (spec 025)."""
	return secrets.token_hex(20)


def set_slug(campaign, method=None) -> None:
	"""Campaign validate hook: a campaign with no page address gets one when it is saved. Staff may change it."""
	if not campaign.get("custom_slug"):
		campaign.custom_slug = generate_slug()


def get_terms(html: str | None) -> str:
	"""The terms as safe HTML: scripts, styles and event handlers are removed before a guest's browser sees them."""
	return clean_html(html) if html else ""


def get_terms_version(html: str | None) -> str | None:
	"""Which terms were shown: a short hash of the cleaned text, so an acceptance names the exact wording."""
	return hashlib.sha256(get_terms(html).encode()).hexdigest()[:16] if html else None
