"""A member offer changes the customer's plan by itself (spec 033): a free add-on, or an upgrade to another package.

The new rows carry the first-invoice discount of spec 029, so the next invoice gives the deal and the one after is full
price. ERPNext invoices every plan row each period, so a change counts from the next invoice and nothing is pro-rated."""

import frappe
from frappe import _
from frappe.utils import cint, flt, fmt_money

from portal.services import (
	first_invoice_discount,
	offer_subscription,
	offers,
	pricing,
	properties,
	property_quotation,
)
from portal.services.area_pricing import VISITS_PER_MONTH
from portal.services.offer_pricing import ADD_ON_GROUP, PACKAGE_GROUP
from portal.services.visit_budget import VISITS_FIELD

FREE_ADD_ON = "Free add-on"
UPGRADE = "Percent off first month"


class PlanNotChanged(frappe.ValidationError):
	pass


def validate_member_deals(campaign, method=None) -> None:
	"""Campaign validate: an offer for existing clients may only hold deals that change the plan by themselves."""
	if campaign.get("custom_audience") != offers.EXISTING_CLIENTS:
		return
	for row in campaign.get("custom_deals") or []:
		if (
			row.deal_type == FREE_ADD_ON
			and frappe.db.get_value("Item", row.item, "item_group") == ADD_ON_GROUP
		):
			continue
		if (
			row.deal_type == UPGRADE
			and frappe.db.get_value("Item", row.package, "item_group") == PACKAGE_GROUP
		):
			continue
		frappe.throw(
			_(
				"Deal row {0}: an offer for existing clients can give a Free add-on (an item in Offer Add-ons) or "
				"Percent off first month with a Package, so accepting it changes the plan by itself."
			).format(row.idx)
		)


def get_deals(campaign: str) -> list:
	return frappe.get_all(
		"Campaign Deal",
		filters={"parent": campaign, "parenttype": "Campaign"},
		fields=["deal_type", "label", "value", "item", "package"],
		order_by="idx",
	)


def get_member_properties(customer: str) -> list[dict]:
	"""The properties with a running plan: the popup asks which one when there are several (Decision 2)."""
	return [
		{"id": row["id"], "address": row["address"]}
		for row in properties.list_properties(customer)
		if get_subscription(row["id"], customer)
	]


def get_subscription(address: str, customer: str):
	name = frappe.db.get_value(
		"Subscription",
		{
			"custom_service_address": address,
			"party_type": "Customer",
			"party": customer,
			"status": ["in", properties.RUNNING_STATUSES],
		},
		"name",
		order_by="start_date asc",
	)
	return frappe.get_doc("Subscription", name) if name else None


def get_owned_subscription(address: str, customer: str):
	properties.assert_owns_property(address, customer)
	subscription = get_subscription(address, customer)
	if not subscription:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
	return subscription


def get_row_item(row) -> str:
	return frappe.get_cached_value("Subscription Plan", row.plan, "item")


def get_package_row(subscription):
	return next((row for row in subscription.plans if offer_subscription.is_package(get_row_item(row))), None)


def get_changes(subscription, campaign: str) -> dict:
	"""The rows each deal adds and removes, and the deals a person must give (an upgrade on an old plan)."""
	rows = [{"plan": row.plan, "qty": cint(row.qty), "percent": 0} for row in subscription.plans]
	added, removed, todos = [], [], []
	for deal in get_deals(campaign):
		if deal.deal_type == FREE_ADD_ON:
			added += get_add_on_rows(rows + added, deal)
		elif deal.deal_type == UPGRADE:
			change = get_upgrade(subscription, deal)
			if change is None:
				todos.append(deal.label)
			else:
				added += change["added"]
				removed += change["removed"]
	return {"added": added, "removed": removed, "todos": todos}


def get_add_on_rows(rows: list[dict], deal) -> list[dict]:
	"""The add-on's monthly plan, first month free. Nothing when the plan already has it."""
	if any(frappe.get_cached_value("Subscription Plan", row["plan"], "item") == deal.item for row in rows):
		return []
	interval = offer_subscription.get_plan_interval(rows[0]["plan"]) if rows else offer_subscription.MONTH
	plan = offer_subscription.get_plan(deal.item, 1, interval)
	if not plan:
		frappe.throw(_("No Subscription Plan bills item {0}.").format(deal.item))
	return [{"plan": plan, "qty": 1, "percent": 100}]


def get_upgrade(subscription, deal) -> dict | None:
	"""The new package's rows from the verified drawing, replacing the old package's. None: a person must do it, on a
	plan made before spec 028 or a drawing staff have not verified (Decision 2)."""
	package_row = get_package_row(subscription)
	address = frappe.get_doc("Address", subscription.custom_service_address)
	if not package_row or not address.custom_lawn_verified:
		return None
	if get_row_item(package_row) == deal.package:
		return {"added": [], "removed": []}
	visits = cint(frappe.get_cached_value("Subscription Plan", package_row.plan, VISITS_FIELD))
	frequency = next(name for name, count in VISITS_PER_MONTH.items() if count == visits)
	try:
		lines = property_quotation.get_lines(address, deal.package, frequency, [])
	except property_quotation.PropertyNotPriced:
		return None
	interval = offer_subscription.get_plan_interval(package_row.plan)
	new_rows, _once_off = offer_subscription.get_plan_rows(lines, interval)
	old_rows = [
		row
		for row in subscription.plans
		if frappe.db.get_value("Item", get_row_item(row), "item_group") != ADD_ON_GROUP
	]
	old_keys = {(row.plan, cint(row.qty)) for row in old_rows}
	new_keys = {(row["plan"], row["qty"]) for row in new_rows}
	return {
		"added": [
			{**row, "percent": flt(deal.value)}
			for row in new_rows
			if (row["plan"], row["qty"]) not in old_keys
		],
		"removed": [row.name for row in old_rows if (row.plan, cint(row.qty)) not in new_keys],
	}


def get_monthly_price(rows: list[dict], customer: str) -> float:
	return sum(pricing.get_billed_rate(row["plan"], row["qty"], customer) * row["qty"] for row in rows)


def get_preview(customer: str, campaign: str, address: str) -> dict:
	"""What accepting would do to this property's plan: the price a month before and after, and what changes."""
	subscription = get_owned_subscription(address, customer)
	changes = get_changes(subscription, campaign)
	before = [{"plan": row.plan, "qty": cint(row.qty), "name": row.name} for row in subscription.plans]
	after = [row for row in before if row["name"] not in changes["removed"]] + changes["added"]
	return {
		"propertyId": address,
		"perMonthBefore": flt(get_monthly_price(before, customer), 2),
		"perMonthAfter": flt(get_monthly_price(after, customer), 2),
		"added": [get_plan_name(row["plan"]) for row in changes["added"]],
		"hasChange": bool(changes["added"] or changes["removed"]),
		"isByHand": bool(changes["todos"]),
	}


def get_plan_name(plan: str) -> str:
	return frappe.get_cached_value("Subscription Plan", plan, "plan_name") or plan


def apply_offer(customer: str, offer: dict, address: str) -> dict:
	"""Accepting: change the plan, write what changed on the Subscription, and hand an old plan's upgrade to the agent."""
	subscription = get_owned_subscription(address, customer)
	preview = get_preview(customer, offer["id"], address)
	changes = get_changes(subscription, offer["id"])
	if changes["added"] or changes["removed"]:
		subscription.plans = [row for row in subscription.plans if row.name not in changes["removed"]]
		for row in changes["added"]:
			subscription.append(
				"plans",
				{"plan": row["plan"], "qty": row["qty"], first_invoice_discount.FIELD: row["percent"]},
			)
		subscription.save(ignore_permissions=True)
		subscription.add_comment("Comment", get_comment(offer, preview))
	for label in changes["todos"]:
		first_invoice_discount.add_agent_todo(
			"Subscription",
			subscription.name,
			_('{0} accepted "{1}" from {2}. Add it to the plan by hand.').format(
				customer, label, offer["name"]
			),
		)
	return preview


def get_comment(offer: dict, preview: dict) -> str:
	return _(
		"Member offer {0}: added {1}. The plan is now {2} a month (was {3}); the deal comes off the next invoice."
	).format(
		offer["name"],
		", ".join(preview["added"]) or _("nothing new"),
		fmt_money(preview["perMonthAfter"], currency="ZAR"),
		fmt_money(preview["perMonthBefore"], currency="ZAR"),
	)
