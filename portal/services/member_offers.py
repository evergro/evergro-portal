"""An offer for existing clients, shown once as a popup on Home (spec 025)."""

import frappe
from frappe import _

from portal.services import home, offers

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
			return get_card(name)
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


def get_card(campaign: str) -> dict:
	values = frappe.db.get_value("Campaign", campaign, offers.FIELDS, as_dict=True)
	return {
		"id": campaign,
		"name": values.campaign_name or campaign,
		"headline": values.custom_headline or values.campaign_name or campaign,
		"offerText": values.custom_offer_text or "",
		"rewardLabel": offers.get_reward_label(values.custom_reward_type, values.custom_reward_value),
		"callToAction": values.custom_call_to_action or _("Yes please"),
		"deals": [
			row.label
			for row in frappe.get_all("Campaign Deal", filters={"parent": campaign}, fields=["label"])
		],
	}


def respond(customer: str, campaign: str, action: str) -> None:
	"""Ownership: the campaign must be an offer this person is being shown now, so no other id works."""
	if action not in ACTIONS:
		frappe.throw(_("Choose Not now or Yes please."), frappe.ValidationError)
	offer = get_member_offer(customer)
	if not offer or offer["id"] != campaign:
		frappe.throw(_("This offer is not available."), frappe.PermissionError)
	frappe.defaults.set_user_default(get_answer_key(campaign), action, frappe.session.user)
	if action == "accepted":
		add_follow_up(customer, offer)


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
