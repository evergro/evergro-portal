"""The public offer page of a Campaign (spec 024)."""

import hashlib
import re
import secrets

import bleach
import frappe
from frappe import _
from frappe.utils import fmt_money, getdate, nowdate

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


TERMS_TAGS = ["h2", "h3", "h4", "p", "br", "ul", "ol", "li", "b", "strong", "i", "em", "a"]
TERMS_LINK = re.compile(r"(https?://|mailto:|tel:)", re.IGNORECASE)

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


def get_offer(slug: str, ref: str | None = None) -> dict:
	"""An unknown, ended or future offer all answer the same, so guests learn nothing about drafts. `ref` is a referral
	code: a customer's gives their first name as `invitedBy`, any other gives none and no error (spec 032)."""
	slug = (slug or "").strip()
	name = find_campaign_name(slug)
	campaign = frappe.db.get_value("Campaign", name, FIELDS, as_dict=True) if name else None
	if not campaign or (slug != STANDARD_SLUG and not is_running(campaign)):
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
		# The standard page is the business's own prices: no reward and no dates, whatever the Campaign holds
		"rewardLabel": None if slug == STANDARD_SLUG else get_campaign_reward_label(campaign),
		"endsOn": str(campaign.custom_end_date)
		if campaign.custom_end_date and slug != STANDARD_SLUG
		else None,
		"invitedBy": get_invited_by(ref),
	}


def get_invited_by(ref) -> str | None:
	from portal.services.referral_signup import get_referrer_first_name

	return get_referrer_first_name(ref) if ref else None


def is_live_page(slug: str) -> bool:
	"""Whether /offer/<slug> shows a page. Unknown, ended, future and draft addresses all answer no, and the visitor lands on standard."""
	return bool(get_offer(slug)["isActive"])


def get_default_offer_slug() -> str | None:
	"""The offer a bare /offer, /promo or /start address and an ended offer lead to: the standard one while it runs,
	else the first running offer for new customers that is not a referral. None when no offer runs."""
	if is_live_page(STANDARD_SLUG):
		return STANDARD_SLUG
	campaigns = frappe.get_all(
		"Campaign",
		filters={"custom_slug": ["is", "set"], "custom_audience": ["!=", EXISTING_CLIENTS]},
		fields=[*FIELDS],
		order_by="creation asc",
	)
	for campaign in campaigns:
		if campaign.custom_reward_type != REFERRAL_DISCOUNT and is_running(campaign):
			return campaign.custom_slug
	return None


def get_default_offer_path(rest: str = "") -> str:
	slug = get_default_offer_slug()
	return "/" if not slug else "/".join(["", "offer", slug, rest]).rstrip("/")


def is_running(campaign) -> bool:
	today = getdate(nowdate())
	if campaign.custom_start_date and getdate(campaign.custom_start_date) > today:
		return False
	return not campaign.custom_end_date or getdate(campaign.custom_end_date) >= today


def get_public_image(url: str | None) -> str | None:
	return url if url and not url.startswith("/private/") else None


REFERRAL_DISCOUNT = "Referral discount"


def get_campaign_reward_label(campaign) -> str | None:
	"""A referral campaign shows the friend their own reward, the free first cut deal, when it has one (spec 032);
	else its percent per friend. The others use the reward value."""
	if campaign.custom_reward_type == REFERRAL_DISCOUNT:
		if frappe.db.exists("Campaign Deal", {"parent": campaign.name, "deal_type": "Free first cut"}):
			return get_reward_label("Free first cut", None)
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
	return None


def generate_slug() -> str:
	"""A long random address, so nobody can guess an offer's page from its name (spec 025)."""
	return secrets.token_hex(20)


def set_slug(campaign, method=None) -> None:
	"""Campaign validate hook: a campaign with no page address gets one when it is saved. Staff may change it."""
	if not campaign.get("custom_slug"):
		campaign.custom_slug = generate_slug()


def is_safe_link(tag: str, name: str, value: str) -> bool:
	"""bleach lets some odd schemes such as `javascript:1` through its protocol list, so links are matched here."""
	return name == "href" and bool(TERMS_LINK.match(value.strip()))


def get_terms(html: str | None) -> str:
	"""The terms as safe HTML: scripts, styles and event handlers are removed before a guest's browser sees them."""
	return bleach.clean(html, tags=TERMS_TAGS, attributes={"a": is_safe_link}, strip=True) if html else ""


def get_terms_version(html: str | None) -> str | None:
	"""Which terms were shown: a short hash of the cleaned text, so an acceptance names the exact wording."""
	return hashlib.sha256(get_terms(html).encode()).hexdigest()[:16] if html else None
