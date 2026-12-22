"""A member offer changes the customer's plan by itself (spec 033): a free add-on, or an upgrade to another package.

The new rows carry the first-invoice discount of spec 029, so the next invoice gives the deal and the one after is full
price. ERPNext invoices every plan row each period, so a change counts from the next invoice and nothing is pro-rated."""

import frappe
from frappe import _
from frappe.utils import cint, flt, fmt_money, getdate, rounded

from portal.services import (
	custom_price,
	first_invoice_discount,
	offer_catalogue,
	offer_pricing,
	offer_subscription,
	offers,
	once_off_order,
	package_options,
	package_parts,
	package_price,
	pricing,
	properties,
	property_quotation,
	service_names,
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
		if is_once_off_deal(row):
			continue
		if (
			row.deal_type == FREE_ADD_ON
			and frappe.db.get_value("Item", row.item, "item_group") == ADD_ON_GROUP
		):
			continue
		if (
			row.deal_type == UPGRADE
			and frappe.db.get_value("Item", row.package, "item_group") == PACKAGE_GROUP
			and not package_options.is_sold_item(row.package)
		):
			continue
		frappe.throw(
			_(
				"Deal row {0}: an offer for existing clients can give a Free add-on (an item in Offer Add-ons), "
				"Percent off first month with a Package, or Percent off first month with a once-off add-on Item "
				"(the clean-up), so accepting it changes the plan or orders the work by itself."
			).format(row.idx)
		)


def is_once_off(item: str | None) -> bool:
	return bool(item) and offer_subscription.is_add_on(item) and not pricing.is_monthly(item)


def is_once_off_deal(deal) -> bool:
	"""A once-off add-on, free or at a percent off (spec 049 Decision 14): ordered for a day, paid now."""
	return deal.deal_type in (FREE_ADD_ON, UPGRADE) and not deal.get("package") and is_once_off(deal.item)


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
		if is_once_off_deal(deal):
			continue
		if deal.deal_type == FREE_ADD_ON:
			if not has_greencare_inside(subscription, deal.item):
				added += get_add_on_rows(rows + added, deal)
		elif deal.deal_type == UPGRADE:
			change = get_upgrade(subscription, deal)
			if change is None:
				todos.append(deal.label)
			else:
				added += change["added"]
				removed += change["removed"]
	return {"added": added, "removed": removed, "todos": todos}


def has_greencare_inside(subscription, item: str) -> bool:
	"""A one-line package price can hold GreenCare already, so the free add-on is not added beside it."""
	row = get_package_row(subscription)
	if (
		item not in offer_catalogue.GREENCARE
		or not row
		or not package_options.is_sold_item(get_row_item(row))
	):
		return False
	price = package_price.find(
		get_row_item(row),
		subscription.party,
		subscription.get("custom_service_address"),
		package_price.get_reading_date(subscription),
	)
	return bool(price and price.custom_extra_item)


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
	if package_options.get_definition(get_row_item(package_row)) == deal.package:
		return {"added": [], "removed": []}
	if custom_price.is_custom(subscription.party, address.name):
		frappe.throw(custom_price.get_agreed_message())
	visits = cint(frappe.get_cached_value("Subscription Plan", package_row.plan, VISITS_FIELD))
	frequency = next(name for name, count in VISITS_PER_MONTH.items() if count == visits)
	try:
		lines = property_quotation.get_lines(address, deal.package, frequency, [])
	except property_quotation.PropertyNotPriced:
		return None
	interval = offer_subscription.get_plan_interval(package_row.plan)
	new_rows, _once_off = offer_subscription.get_plan_rows(lines, interval)
	# The line the price is written from on accept
	new_rows[0]["line"] = lines[0]
	old_rows = [
		row
		for row in subscription.plans
		if frappe.db.get_value("Item", get_row_item(row), "item_group") != ADD_ON_GROUP
	]
	now = get_subscription_price([{"plan": row.plan, "qty": cint(row.qty)} for row in old_rows], subscription)
	if now is None:
		return None
	old_keys = {(row.plan, cint(row.qty)) for row in old_rows}
	new_keys = {(row["plan"], row["qty"]) for row in new_rows}
	return {
		"added": [
			{**row, "percent": get_upgrade_percent(flt(deal.value), lines[0], now)}
			for row in new_rows
			if (row["plan"], row["qty"]) not in old_keys
		],
		"removed": [row.name for row in old_rows if (row.plan, cint(row.qty)) not in new_keys],
	}


def get_upgrade_percent(value: float, line: dict, price_now: float) -> float:
	"""The deal is off what the upgrade adds, not the whole line. A package row's percent is of its visit part
	(see first_invoice_discount.get_line_share)."""
	parts = package_parts.read(line)
	return value * max(parts["rate"] - price_now, 0) / parts["visit_amount"]


def get_monthly_price(rows: list[dict], customer: str, address: str | None = None, on_date=None) -> float:
	return sum(
		row["line"]["rate"]
		if row.get("line")
		else pricing.get_billed_rate(row["plan"], row["qty"], customer, on_date, address) * row["qty"]
		for row in rows
	)


def get_preview(customer: str, campaign: str, address: str) -> dict:
	"""What accepting would do to this property's plan: the price a month before and after, and what changes."""
	subscription = get_owned_subscription(address, customer)
	changes = get_changes(subscription, campaign)
	before = [{"plan": row.plan, "qty": cint(row.qty), "name": row.name} for row in subscription.plans]
	after = [row for row in before if row["name"] not in changes["removed"]] + changes["added"]
	once_off = get_once_off(campaign, address)
	return {
		"onceOff": [{"name": row["name"], "amount": row["amount"]} for row in once_off],
		"amountNow": flt(sum(row["amount"] for row in once_off), 2),
		"startDates": [str(day) for day in offer_subscription.get_start_dates(address)] if once_off else [],
		"propertyId": address,
		"perMonthBefore": get_cents(get_subscription_price(before, subscription)),
		"perMonthAfter": get_cents(get_subscription_price(after, subscription)),
		"added": get_added_names(changes["added"]),
		"hasChange": bool(changes["added"] or changes["removed"] or once_off),
		"isByHand": bool(changes["todos"]),
	}


def get_subscription_price(rows: list[dict], subscription) -> float | None:
	"""What the rows cost a month on this subscription's property. None when a price is missing."""
	day = package_price.get_reading_date(subscription)
	if not package_price.is_subscription_priced(subscription, day, rows):
		return None
	return get_monthly_price(rows, subscription.party, subscription.get("custom_service_address"), day)


def get_cents(amount: float | None) -> float | None:
	return None if amount is None else flt(amount, 2)


def get_once_off(campaign: str, address: str) -> list[dict]:
	"""Each once-off deal at the property's own price (the clean-up from its drawing, spec 045), less the deal."""
	rows = []
	for deal in get_deals(campaign):
		if not is_once_off_deal(deal):
			continue
		price = get_once_off_price(address, deal.item)
		percent = 100 if deal.deal_type == FREE_ADD_ON else flt(deal.value)
		rows.append(
			{
				"item": deal.item,
				"name": frappe.db.get_value("Item", deal.item, "item_name"),
				# To the whole rand, as the invoice rounds, so the price shown is the price paid
				"amount": flt(rounded(price * (100 - percent) / 100)),
			}
		)
	return rows


def get_once_off_price(address: str, item: str) -> float:
	areas = property_quotation.get_areas(frappe.get_doc("Address", address))
	price = next((row["onceOff"] for row in offer_pricing.get_add_ons(areas) if row["id"] == item), None)
	if price is None:
		frappe.throw(_("{0} has no price for this property yet. Please contact us.").format(item))
	return flt(price)


def get_standalone_name(plan: str) -> str:
	"""A plan's name with how often, since nothing beside it says so. An add-on's name is its own."""
	label = properties.get_plan_label(plan)
	if not service_names.get_service_label(properties.get_plan_item(plan)):
		return label
	visits = cint(frappe.get_cached_value("Subscription Plan", plan, VISITS_FIELD))
	return service_names.add_frequency(label, visits)


def get_added_names(rows: list[dict]) -> list[str]:
	"""The new plan's rows as the customer reads them: a package's slices are not named beside it."""
	items = [properties.get_plan_item(row["plan"]) for row in rows]
	has_package = any(offer_subscription.is_package(item) for item in items)
	hidden = service_names.SLICE_ITEMS if has_package else []
	names = [
		get_standalone_name(row["plan"]) for row, item in zip(rows, items, strict=True) if item not in hidden
	]
	return list(dict.fromkeys(names))


def apply_offer(customer: str, offer: dict, address: str, day=None) -> dict:
	"""Accepting: change the plan, write what changed on the Subscription, order a once-off deal for the chosen day and
	invoice it now, and hand an old plan's upgrade to the agent. The invoice is paid in the portal's own checkout."""
	subscription = get_owned_subscription(address, customer)
	preview = get_preview(customer, offer["id"], address)
	if preview["onceOff"] and str(getdate(day) if day else "") not in preview["startDates"]:
		frappe.throw(_("Choose one of the days shown."))
	changes = get_changes(subscription, offer["id"])
	if changes["added"] or changes["removed"]:
		subscription.plans = [row for row in subscription.plans if row.name not in changes["removed"]]
		start = package_price.get_price_start(subscription.current_invoice_start)
		for row in changes["added"]:
			if row.get("line"):
				package_price.set_from_line(row["line"], customer, address, start)
			subscription.append(
				"plans",
				{"plan": row["plan"], "qty": row["qty"], first_invoice_discount.FIELD: row["percent"]},
			)
		subscription.save(ignore_permissions=True)
		subscription.add_comment("Comment", get_comment(offer, preview))
	preview["invoice"] = order_once_off(customer, offer["id"], address, day) if preview["onceOff"] else None
	for label in changes["todos"]:
		first_invoice_discount.add_agent_todo(
			"Subscription",
			subscription.name,
			_('{0} accepted "{1}" from {2}. Add it to the plan by hand.').format(
				customer, label, offer["name"]
			),
		)
	return preview


def order_once_off(customer: str, campaign: str, address: str, day) -> str | None:
	"""The Sales Order for the day and its invoice now (spec 049 Decision 14). Returns the invoice when money is due."""
	lines = [
		{"item_code": row["item"], "qty": 1, "rate": row["amount"], "description": row["name"]}
		for row in get_once_off(campaign, address)
	]
	with once_off_order.as_system_user():
		order = once_off_order.insert_order(customer, address, lines, day)
		invoice = once_off_order.make_invoice(order)
	return invoice if sum(line["rate"] for line in lines) > 0 else None


def get_comment(offer: dict, preview: dict) -> str:
	added = ", ".join(preview["added"]) or _("nothing new")
	if preview["perMonthAfter"] is None:
		return _("Member offer {0}: added {1}. The deal comes off the next invoice.").format(
			offer["name"], added
		)
	return _(
		"Member offer {0}: added {1}. The plan is now {2} a month (was {3}); the deal comes off the next invoice."
	).format(
		offer["name"],
		added,
		fmt_money(preview["perMonthAfter"], currency="ZAR"),
		fmt_money(preview["perMonthBefore"] or 0, currency="ZAR"),
	)
