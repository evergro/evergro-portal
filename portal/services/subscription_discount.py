"""The discount staff agree on a plan (spec 070 Decision 13): a percent, an amount a month, or both, off every invoice.

It has fields of its own because the referral owns `additional_discount_amount`, and ERPNext's own percent, when set,
replaces every amount. A percent follows a price increase, which a hand price does not."""

import frappe
from frappe import _
from frappe.utils import flt

from portal.services import offer_subscription
from portal.services.plan_pause import PAUSE_FEE_ITEM

MANAGER = "Sales Manager"
PERCENT, AMOUNT = "custom_discount_percent", "custom_discount_amount"


def assert_allowed(subscription) -> None:
	"""Subscription validate: only a Sales Manager changes the discount. A save that leaves it alone is anyone's."""
	percent, amount = flt(subscription.get(PERCENT)), flt(subscription.get(AMOUNT))
	if percent < 0 or percent > 100 or amount < 0:
		frappe.throw(_("The discount percent is between 0 and 100, and the discount a month is not below 0."))
	before = subscription.get_doc_before_save() or {}
	is_changed = (percent, amount) != (flt(before.get(PERCENT)), flt(before.get(AMOUNT)))
	if is_changed and MANAGER not in frappe.get_roles():
		frappe.throw(_("Only a Sales Manager can change a plan's discount."), frappe.PermissionError)


def get_discount(subscription, total: float, months: int = 1) -> float:
	"""What comes off an invoice of `months` months. `total` is what its lines add up to."""
	amount = flt(subscription.get(AMOUNT)) * months
	return flt(total * flt(subscription.get(PERCENT)) / 100 + amount, 2)


def apply(invoice, method=None) -> None:
	"""Sales Invoice before_validate, after every other discount: added to the invoice's one discount amount. An
	amendment (a late fee) keeps the amount it copied."""
	if not invoice.is_new() or invoice.get("amended_from") or not invoice.get("subscription"):
		return
	if any(item.item_code == PAUSE_FEE_ITEM for item in invoice.items):
		return
	fields = [PERCENT, AMOUNT]
	subscription = frappe.db.get_value("Subscription", invoice.subscription, fields, as_dict=True)
	total = flt(sum(flt(flt(item.rate) * flt(item.qty), 2) for item in invoice.items), 2)
	months = offer_subscription.get_months_per_invoice(invoice.subscription)
	discount = get_discount(subscription, total, months)
	if discount <= 0:
		return
	# ERPNext works the amount out again from its own percent when there is one, so that percent becomes rands here
	already = flt(invoice.get("discount_amount"))
	if flt(invoice.get("additional_discount_percentage")):
		already = total * flt(invoice.additional_discount_percentage) / 100
		invoice.additional_discount_percentage = 0
	invoice.apply_discount_on = invoice.get("apply_discount_on") or "Grand Total"
	invoice.discount_amount = min(flt(already + discount, 2), total)
