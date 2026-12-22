"""A Campaign's own questions and what each answer does (specs 025, 026)."""

import frappe
from frappe import _

from portal.services import offers, package_options
from portal.services.area_pricing import FREQUENCIES

DEAL_TYPES_WITH_ITEM = ("Free add-on",)

# The default picture of a question with no Image of its own (spec 048 Decisions 10 and 11), by question key. The files
# are in portal/public/images/questions; a real photo with the same name replaces one. Other keys get no picture.
QUESTION_PHOTOS_PATH = "/assets/portal/images/questions/{0}.webp"
QUESTION_PHOTOS = {
	"goal": "lawn",
	"look": "lawn",
	"frequency": "lawn",
	"bother": "beds",
	"beds": "beds",
	"wow": "beds",
	"home": "dog",
	"dog": "dog",
	"pool": "pool",
	"lastcut": "overgrown",
}


def get_question_image(key: str, own: str | None) -> str | None:
	"""Desk wins: the question's own Image, else the default picture for its key, else none (never the hero)."""
	if own:
		return own
	photo = QUESTION_PHOTOS.get(key)
	return QUESTION_PHOTOS_PATH.format(photo) if photo else None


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
				"image": None,
				"answers": [],
			},
		)
		# Staff may set the Image on any row of the question, not only the first
		question["image"] = question["image"] or offers.get_public_image(row.image)
		question["answers"].append(
			{
				"key": row.answer_key,
				"label": row.answer_label,
				"reply": row.answer_reply or "",
			}
		)
	return [
		{**question, "image": get_question_image(question["key"], question["image"])}
		for question in questions.values()
	]


def get_effects(campaign: str, answers: dict) -> dict:
	"""What the visitor's answers do, in question order. An answer that is not one of the campaign's is ignored.
	`answers` keeps each chosen answer's effect with its reason, so the plan can say why (spec 026 Decision 7)."""
	effects = {"packages": [], "addOns": [], "frequency": None, "answers": []}
	rows = frappe.get_all(
		"Campaign Question",
		filters={"parent": campaign, "parenttype": "Campaign"},
		fields=["question_key", "answer_key", "effect", "effect_value", "reason"],
		order_by="idx",
	)
	for row in rows:
		if answers.get(row.question_key) != row.answer_key:
			continue
		effects["answers"].append(
			{"effect": row.effect, "value": row.effect_value, "reason": row.reason or ""}
		)
		if row.effect == "Suggest package":
			effects["packages"].append(row.effect_value)
		elif row.effect == "Add add-on":
			effects["addOns"].append(row.effect_value)
		elif row.effect == "Set frequency":
			effects["frequency"] = row.effect_value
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
	if row.effect == "Suggest package" and package_options.is_sold_item(row.effect_value):
		frappe.throw(_("Row {0}: choose the package, not an Item sold for it.").format(row.idx))
	if row.effect == "Set frequency" and row.effect_value not in FREQUENCIES:
		frappe.throw(_("Row {0}: choose Weekly or Fortnightly.").format(row.idx))


def validate_deal(row) -> None:
	if row.deal_type in DEAL_TYPES_WITH_ITEM and not row.item:
		frappe.throw(_("Deal row {0}: choose the add-on item.").format(row.idx))
	if row.deal_type == "Coupon Code" and not row.coupon_code:
		frappe.throw(_("Deal row {0}: choose the Coupon Code.").format(row.idx))
	if row.deal_type == "Percent off first month" and not 0 < (row.value or 0) <= 100:
		frappe.throw(_("Deal row {0}: the percent must be above 0 and at most 100.").format(row.idx))
	if row.requires_answer and ":" not in row.requires_answer:
		frappe.throw(_("Deal row {0}: write the answer as question:answer.").format(row.idx))
