"""An offer for existing clients, shown once as a popup on Home (spec 025)."""

import frappe
from frappe import _

from portal.services import home, member_offer_plans, offers

# A default key must be a scrubbed word, or Frappe reads it as a user permission and ignores the value
ANSWER_DEFAULT = "portal_member_offer_{0}"
ACTIONS = ("accepted", "dismissed")


def get_member_offer(customer: str) -> dict | None:
	"""The first running offer for existing clients this person has not answered. Never while the guide is open,
	and only for a customer who chose to hear about promotions."""
	if home.is_guide_shown(customer) or not has_promotions_on(customer):
		return None
	for name in get_running_campaigns():
		if not get_answer(name):
			return get_card(name, customer)
	return None


def has_promotions_on(customer: str) -> bool:
	return bool(frappe.db.exists("Customer Notification Setting", {"customer": customer, "promotions": 1}))


def get_running_campaigns() -> list[str]:
	names = frappe.get_all(
		"Campaign", filters={"custom_audience": offers.EXISTING_CLIENTS}, pluck="name", order_by="creation"
	)
	return [name for name in names if offers.is_running(frappe.get_doc("Campaign", name))]


def get_answer_key(campaign: str) -> str:
	return frappe.scrub(ANSWER_DEFAULT.format(campaign))


def get_answer(campaign: str) -> str | None:
	return frappe.defaults.get_user_default(get_answer_key(campaign), frappe.session.user)


def get_card(campaign: str, customer: str) -> dict:
	values = frappe.db.get_value("Campaign", campaign, offers.FIELDS, as_dict=True)
	return {
		"id": campaign,
		"name": values.campaign_name or campaign,
		"headline": values.custom_headline or values.campaign_name or campaign,
		"offerText": values.custom_offer_text or "",
		"rewardLabel": offers.get_campaign_reward_label(values),
		"callToAction": values.custom_call_to_action or _("Yes please"),
		"deals": [
			row.label
			for row in frappe.get_all("Campaign Deal", filters={"parent": campaign}, fields=["label"])
		],
		"properties": member_offer_plans.get_member_properties(customer),
	}


def get_shown_offer(customer: str, campaign: str) -> dict:
	"""Ownership: the campaign must be an offer this person is being shown now, so no other id works."""
	offer = get_member_offer(customer)
	if not offer or offer["id"] != campaign:
		frappe.throw(_("This offer is not available."), frappe.PermissionError)
	return offer


def get_preview(customer: str, campaign: str, property_id: str) -> dict:
	get_shown_offer(customer, campaign)
	return member_offer_plans.get_preview(customer, campaign, property_id)


def respond(
	customer: str, campaign: str, action: str, property_id: str | None = None, day: str | None = None
) -> dict | None:
	"""Accepting changes the plan of the chosen property (spec 033); an offer without deals, or a customer without a
	running plan, still goes to the agent as a ToDo."""
	if action not in ACTIONS:
		frappe.throw(_("Choose Not now or Yes please."), frappe.ValidationError)
	offer = get_shown_offer(customer, campaign)
	result = None
	if action == "accepted":
		result = accept(customer, offer, property_id, day)
	frappe.defaults.set_user_default(get_answer_key(campaign), action, frappe.session.user)
	return result


def accept(customer: str, offer: dict, property_id: str | None, day: str | None = None) -> dict | None:
	if not member_offer_plans.get_deals(offer["id"]) or not offer["properties"]:
		add_follow_up(customer, offer)
		return None
	if not property_id and len(offer["properties"]) == 1:
		property_id = offer["properties"][0]["id"]
	if not property_id:
		frappe.throw(_("Choose the property for this offer."))
	return member_offer_plans.apply_offer(customer, offer, property_id, day)


def add_follow_up(customer: str, offer: dict) -> None:
	"""The office adds the deal to the customer's plan by hand for now: a ToDo for the follow-up agent."""
	agent = frappe.db.get_single_value("Evergro Portal Settings", "quote_follow_up_agent")
	if not agent:
		frappe.log_error(title="Member offer accepted, no follow-up agent", message=offer["id"])
		return
	frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": agent,
			"reference_type": "Customer",
			"reference_name": customer,
			"description": _("{0} accepted the offer {1}. Add it to their plan.").format(
				customer, offer["name"]
			),
		}
	).insert(ignore_permissions=True)
