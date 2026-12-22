"""Who Home asks to save a card (spec 071). Only a customer whose card would really be charged; it locks nothing."""

import frappe
from frappe_paystack.utils.customer_kind import is_commercial
from frappe_paystack.utils.subscription import auto_charge_companies

from portal.services import sign_up_lock
from portal.services.properties import RUNNING_STATUSES


def get_card_prompt(customer: str, checklist: dict, is_guide_shown: bool) -> dict | None:
	"""`checklist` is Home's own, which already knows the card and the billing day. The setup guide asks for the card
	itself, so the prompt waits until the guide is gone."""
	if checklist["card"] or is_guide_shown or sign_up_lock.is_sign_up_unpaid(customer):
		return None
	if not has_collected_plan(customer):
		return None
	return {"hasBillingDay": checklist["billingDay"]}


def pays_by_transfer(customer: str) -> bool:
	"""A commercial group with no saved card pays by EFT, so no screen speaks of a card to them."""
	company = frappe.defaults.get_global_default("company")
	if not is_commercial(customer, company):
		return False
	return not frappe.db.exists("Paystack Customer Authorization", {"customer": customer, "active": 1})


def has_collected_plan(customer: str) -> bool:
	"""A running plan, not ending, that frappe_paystack collects from a card. Commercial groups pay by transfer."""
	companies = frappe.get_all(
		"Subscription",
		filters={
			"party_type": "Customer",
			"party": customer,
			"status": ["in", RUNNING_STATUSES],
			"cancel_at_period_end": 0,
		},
		pluck="company",
		distinct=True,
		order_by="company asc",
	)
	collected = set(companies) & set(auto_charge_companies())
	return any(not is_commercial(customer, company) for company in collected)
