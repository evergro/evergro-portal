"""A Campaign's own questions and what each answer does (spec 025)."""

import frappe
from frappe import _

from portal.services import offers
from portal.services.area_pricing import FREQUENCIES

MEASURES = ("grass", "paving", "beds")
DEAL_TYPES_WITH_ITEM = ("Free add-on",)


def get_flow(slug: str) -> dict:
	"""The offer and its questions in order. An unknown or ended campaign answers like the offer page does."""
	offer = offers.get_offer(slug)
	if not offer["isActive"] or offer.get("isMembersOnly"):
		return {"offer": offer, "questions": []}
	return {"offer": offer, "questions": get_questions(get_campaign_name(slug))}


def get_campaign_name(slug: str) -> str | None:
	return offers.find_campaign_name(slug)


def get_questions(campaign: str) -> list[dict]:
	rows = frappe.get_all(
		"Campaign Question",
		filters={"parent": campaign, "parenttype": "Campaign"},
		fields=[
			"question_key",
			"question",
			"why",
			"answer_key",
			"answer_label",
			"answer_hint",
			"answer_reply",
			"lead_in",
			"image",
			"effect",
			"effect_value",
		],
		order_by="idx",
	)
	questions: dict[str, dict] = {}
	for row in rows:
		question = questions.setdefault(
			row.question_key,
			{
				"key": row.question_key,
				"title": row.question,
				"why": row.why or "",
				"leadIn": row.lead_in or "",
				"image": offers.get_public_image(row.image),
				"answers": [],
			},
		)
		question["answers"].append(
			{
				"key": row.answer_key,
				"label": row.answer_label,
				"hint": row.answer_hint or "",
				"reply": row.answer_reply or "",
				"measure": row.effect_value if row.effect == "Ask to measure" else None,
			}
		)
	return list(questions.values())


def get_effects(campaign: str, answers: dict) -> dict:
	"""What the visitor's answers do. An answer that is not one of the campaign's is ignored."""
	effects = {"packages": [], "addOns": [], "frequency": None, "measures": [], "reasons": []}
	rows = frappe.get_all(
		"Campaign Question",
		filters={"parent": campaign, "parenttype": "Campaign"},
		fields=["question_key", "answer_key", "effect", "effect_value", "reason"],
		order_by="idx",
	)
	for row in rows:
		if answers.get(row.question_key) != row.answer_key:
			continue
		if row.reason:
			effects["reasons"].append(row.reason)
		if row.effect == "Suggest package":
			effects["packages"].append(row.effect_value)
		elif row.effect == "Add add-on":
			effects["addOns"].append(row.effect_value)
		elif row.effect == "Set frequency":
			effects["frequency"] = row.effect_value
		elif row.effect == "Ask to measure":
			effects["measures"].append(row.effect_value)
	return effects


def validate_campaign(campaign, method=None) -> None:
	"""Doc event: a bad effect would fail at a visitor's screen, so it fails here when staff save."""
	seen = set()
	for row in campaign.get("custom_questions") or []:
		key = (row.question_key, row.answer_key)
		if key in seen:
			frappe.throw(
				_("Row {0}: {1} already has an answer {2}.").format(row.idx, row.question_key, row.answer_key)
			)
		seen.add(key)
		validate_effect(row)
	for row in campaign.get("custom_deals") or []:
		validate_deal(row)


def validate_effect(row) -> None:
	group = {"Suggest package": "Offer Packages", "Add add-on": "Offer Add-ons"}.get(row.effect)
	if group and frappe.db.get_value("Item", row.effect_value, "item_group") != group:
		frappe.throw(
			_("Row {0}: {1} is not an item in the group {2}.").format(row.idx, row.effect_value, group)
		)
	if row.effect == "Set frequency" and row.effect_value not in FREQUENCIES:
		frappe.throw(_("Row {0}: choose Weekly or Fortnightly.").format(row.idx))
	if row.effect == "Ask to measure" and row.effect_value not in MEASURES:
		frappe.throw(_("Row {0}: measure grass, paving or beds.").format(row.idx))


def validate_deal(row) -> None:
	if row.deal_type in DEAL_TYPES_WITH_ITEM and not row.item:
		frappe.throw(_("Deal row {0}: choose the add-on item.").format(row.idx))
	if row.deal_type == "Coupon Code" and not row.coupon_code:
		frappe.throw(_("Deal row {0}: choose the Coupon Code.").format(row.idx))
	if row.deal_type == "Percent off first month" and not 0 < (row.value or 0) <= 100:
		frappe.throw(_("Deal row {0}: the percent must be above 0 and at most 100.").format(row.idx))
	if row.requires_answer and ":" not in row.requires_answer:
		frappe.throw(_("Deal row {0}: write the answer as question:answer.").format(row.idx))
