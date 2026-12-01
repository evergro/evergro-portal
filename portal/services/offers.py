"""The public offer page of a Campaign (spec 024)."""

import frappe
from frappe import _
from frappe.utils import fmt_money, getdate, nowdate

FIELDS = (
	"name",
	"campaign_name",
	"custom_slug",
	"custom_start_date",
	"custom_end_date",
	"custom_headline",
	"custom_offer_text",
	"custom_hero_image",
	"custom_call_to_action",
	"custom_reward_type",
	"custom_reward_value",
)


def get_offer(slug: str) -> dict:
	"""An unknown, ended or future offer all answer the same, so guests learn nothing about drafts."""
	slug = (slug or "").strip().lower()
	campaign = frappe.db.get_value("Campaign", {"custom_slug": slug}, FIELDS, as_dict=True) if slug else None
	if not campaign or not is_running(campaign):
		return {"slug": slug, "isActive": False}
	return {
		"slug": slug,
		"isActive": True,
		"name": campaign.campaign_name or campaign.name,
		"headline": campaign.custom_headline or campaign.campaign_name or campaign.name,
		"offerText": campaign.custom_offer_text or "",
		"heroImage": get_public_image(campaign.custom_hero_image),
		"callToAction": campaign.custom_call_to_action or _("Get my price"),
		"rewardLabel": get_reward_label(campaign.custom_reward_type, campaign.custom_reward_value),
		"endsOn": str(campaign.custom_end_date) if campaign.custom_end_date else None,
	}


def is_running(campaign) -> bool:
	today = getdate(nowdate())
	if campaign.custom_start_date and getdate(campaign.custom_start_date) > today:
		return False
	return not campaign.custom_end_date or getdate(campaign.custom_end_date) >= today


def get_public_image(url: str | None) -> str | None:
	return url if url and not url.startswith("/private/") else None


def get_reward_label(reward_type: str | None, value: float | None) -> str | None:
	if reward_type == "Discount %" and value:
		return _("{0}% off").format(f"{value:g}")
	if reward_type == "Fixed price" and value:
		return _("{0} a visit").format(fmt_money(value, precision=0, currency="ZAR"))
	if reward_type == "Free first cut":
		return _("First cut free")
	if reward_type == "Customer group":
		return _("Member prices")
	return None
