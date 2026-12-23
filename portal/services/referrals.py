import random

import frappe
from frappe import _
from frappe.utils import flt, get_url, getdate, nowdate

from portal.services import offer_subscription, package_options, package_price, pricing

SETTINGS = "Evergro Portal Settings"
LIVE_SUBSCRIPTION_STATUSES = ("Active", "Past Due Date", "Unpaid")


def get_or_create_code(customer: str) -> str:
	code = frappe.db.get_value("Customer", customer, "custom_referral_code")
	if code:
		return code
	code = make_unique_code(frappe.db.get_value("Customer", customer, "customer_name"))
	frappe.db.set_value("Customer", customer, "custom_referral_code", code)
	return code


def make_unique_code(customer_name: str) -> str:
	first_name = (
		"".join(letter for letter in customer_name.split()[0].upper() if letter.isalpha()) or "FRIEND"
	)
	for _attempt in range(50):
		code = f"{first_name}{random.randint(100, 999)}"
		if not frappe.db.exists("Customer", {"custom_referral_code": code}):
			return code
	frappe.throw(_("Could not make a unique referral code."))


def get_friend_status(referral: dict) -> str:
	"""Pending, Active, Paused or Ended. Worked out each time, never stored, so it cannot drift.

	A friend is Active only after paying an invoice and while nothing is overdue (owner, 2026-12-01)."""
	friend = referral.get("referred_customer")
	if not friend:
		return "Pending"
	if not has_live_subscription(friend):
		return "Ended" if has_ever_subscribed(friend) else "Pending"
	if not has_paid_invoice(friend):
		return "Pending"
	return "Paused" if has_overdue_invoice(friend) else "Active"


def has_live_subscription(customer: str) -> bool:
	return bool(
		frappe.db.exists(
			"Subscription",
			{"party_type": "Customer", "party": customer, "status": ["in", LIVE_SUBSCRIPTION_STATUSES]},
		)
	)


def has_ever_subscribed(customer: str) -> bool:
	return bool(frappe.db.exists("Subscription", {"party_type": "Customer", "party": customer}))


def has_paid_invoice(customer: str) -> bool:
	return bool(frappe.db.exists("Sales Invoice", {"customer": customer, "docstatus": 1, "status": "Paid"}))


def has_overdue_invoice(customer: str) -> bool:
	return bool(
		frappe.db.exists(
			"Sales Invoice",
			{
				"customer": customer,
				"docstatus": 1,
				"outstanding_amount": [">", 0],
				"due_date": ["<", nowdate()],
			},
		)
	)


def get_referrals(referrer: str) -> list[dict]:
	return frappe.get_all(
		"Customer Referral",
		filters={"referrer": referrer},
		fields=["name", "referred_name", "referred_customer", "referred_on", "campaign"],
		order_by="referred_on desc, creation desc",
	)


def get_percent_per_friend() -> float:
	return flt(frappe.db.get_single_value(SETTINGS, "referral_percent_per_friend"))


def get_campaign_terms(campaign: str | None) -> dict | None:
	"""The percent and cap of a Referral discount Campaign. A friend with none of it uses the Portal Settings."""
	if not campaign:
		return None
	values = frappe.db.get_value(
		"Campaign",
		campaign,
		["custom_reward_type", "custom_referral_percent", "custom_referral_cap"],
		as_dict=True,
	)
	if (
		not values
		or values.custom_reward_type != "Referral discount"
		or not flt(values.custom_referral_percent)
	):
		return None
	return {"percent": flt(values.custom_referral_percent), "cap": flt(values.custom_referral_cap)}


def get_friend_percent(referral) -> float:
	terms = get_campaign_terms(referral.get("campaign"))
	return terms["percent"] if terms else get_percent_per_friend()


def get_discount_percent(referrer: str) -> float:
	"""Each active friend adds their percent: the Campaign's when they joined through a Referral discount Campaign,
	else the Settings one. The cap is the Campaign's when any active friend joined through one, else the Settings cap."""
	active = [referral for referral in get_referrals(referrer) if get_friend_status(referral) == "Active"]
	caps = [
		terms["cap"]
		for terms in map(get_campaign_terms, [row.get("campaign") for row in active])
		if terms and terms["cap"]
	]
	cap = max(caps) if caps else flt(frappe.db.get_single_value(SETTINGS, "referral_percent_cap"))
	return min(cap, sum(get_friend_percent(referral) for referral in active))


def get_referral(customer: str) -> dict:
	percent_per_friend = get_percent_per_friend()
	friends = []
	for referral in get_referrals(customer):
		status = get_friend_status(referral)
		friends.append(
			{
				"name": referral.referred_name,
				"month": getdate(referral.referred_on).strftime("%B %Y"),
				"status": status,
				"percent": get_friend_percent(referral) if status == "Active" else 0,
			}
		)
	code = get_or_create_code(customer)
	return {
		"code": code,
		"url": f"{get_url()}/refer/{code}",
		"percentPerFriend": percent_per_friend,
		"maxPercent": flt(frappe.db.get_single_value(SETTINGS, "referral_percent_cap")),
		"currentPercent": get_discount_percent(customer),
		"referrals": friends,
	}


def get_standard_visit_total(subscription) -> float:
	"""What the standard visit costs on this subscription, at the rate the invoice bills, so a plan priced from the price
	list (cost 0) counts too (spec 032 Decision 6). Add-on, beds and GreenCare lines are left out."""
	item_group = frappe.db.get_single_value(SETTINGS, "referral_item_group")
	on_date = subscription.current_invoice_start or nowdate()
	total = 0.0
	for line in subscription.plans:
		item = frappe.db.get_value("Subscription Plan", line.plan, "item")
		if package_options.is_sold_item(item):
			# One line holds the whole package; the price remembers its standard visit part (spec 070 Decision 10)
			price = package_price.get(
				item,
				subscription.party,
				subscription.get("custom_service_address"),
				package_price.get_reading_date(subscription),
			)
			total += flt(price.custom_referral_base) * flt(line.qty)
		elif frappe.db.get_value("Item", item, "item_group") == item_group:
			rate = pricing.get_billed_rate(line.plan, line.qty, subscription.party, on_date)
			# An older plan billed every week holds one visit's price
			total += rate * flt(line.qty) * offer_subscription.get_invoices_a_month(line.plan)
	# A yearly invoice covers twelve months, so it takes twelve months of the discount (spec 043 Decision 9),
	# and one paid per visit covers a part of a month
	return total * offer_subscription.get_months_per_invoice(subscription.name)


def sync_discount(referrer: str) -> None:
	"""Put the referral discount on each live subscription of the referrer. This owns `additional_discount_amount`."""
	if not frappe.db.get_single_value(SETTINGS, "referral_item_group"):
		frappe.log_error(
			"Referral discount not applied",
			_("Set the standard visit item group in Evergro Portal Settings."),
		)
		return
	if is_commercial_customer(referrer):
		return
	percent = get_discount_percent(referrer)
	for name in frappe.get_all(
		"Subscription",
		{"party_type": "Customer", "party": referrer, "status": ["in", LIVE_SUBSCRIPTION_STATUSES]},
		pluck="name",
	):
		subscription = frappe.get_doc("Subscription", name)
		if not package_price.is_subscription_priced(subscription):
			package_price.log_missing(name, "The referral discount was")
			continue
		amount = flt(percent / 100 * get_standard_visit_total(subscription), 2)
		if flt(subscription.additional_discount_amount) != amount:
			subscription.db_set("additional_discount_amount", amount)


def is_commercial_customer(customer: str) -> bool:
	from frappe_paystack.utils.customer_kind import is_commercial

	return is_commercial(customer, frappe.defaults.get_global_default("company"))


def sync_discounts() -> None:
	"""Daily: a friend who paid, went overdue or left changes the referrer's discount."""
	for referrer in frappe.get_all("Customer Referral", pluck="referrer", distinct=True):
		sync_discount(referrer)
