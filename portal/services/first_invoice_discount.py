"""The offer's reward and deals as line discounts on a subscription's first invoice (spec 029 Decision 8).

Sign-up writes a percent on the plan rows it applies to; the Sales Invoice hooks copy it to the matching invoice lines'
standard `discount_percentage` on the first invoice, then clear it, so the second invoice is full price. The
subscription's own discount stays the referral's (spec 010)."""

import frappe
from frappe import _
from frappe.utils import flt

from portal.services import offer_catalogue, offer_subscription, package_options, package_parts, package_price

FIELD = "custom_first_invoice_discount_percent"
SETTINGS = "Evergro Portal Settings"


def get_row_percents(subscription: str, on_date=None) -> dict[str, float]:
	"""Item code to percent for the plan rows that still carry a first-invoice discount. A package line's percent is
	taken on its visit part only, as of `on_date`."""
	rows = frappe.get_all(
		"Subscription Plan Detail",
		filters={"parent": subscription, "parenttype": "Subscription", FIELD: [">", 0]},
		fields=["plan", FIELD],
	)
	percents = {frappe.db.get_value("Subscription Plan", row.plan, "item"): flt(row[FIELD]) for row in rows}
	if not percents:
		return percents
	doc = frappe.get_doc("Subscription", subscription)
	return {item: percent * get_line_share(doc, item, on_date) for item, percent in percents.items()}


def get_line_share(subscription, item: str, on_date=None) -> float:
	"""How much of the item's line a visit discount applies to: all of it, except a package line, which holds GreenCare
	too (spec 070 Decision 10)."""
	if not package_options.is_sold_item(item):
		return 1.0
	price = package_price.get(item, subscription.party, subscription.get("custom_service_address"), on_date)
	return package_price.get_visit_share(price)


def apply_discounts(invoice, method=None) -> None:
	"""Sales Invoice before_validate, after the billing day. Only a new invoice made from a monthly subscription; a
	yearly one takes its discounts as one amount in `apply_year_discount`."""
	if not invoice.is_new() or invoice.get("amended_from") or not invoice.get("subscription"):
		return
	if offer_subscription.get_months_per_invoice(invoice.subscription) > 1:
		return
	percents = get_row_percents(invoice.subscription, invoice.from_date)
	for item in invoice.items:
		if percents.get(item.item_code):
			set_line_discount(item, percents[item.item_code])


def apply_year_discount(invoice, method=None) -> None:
	"""Sales Invoice before_validate, last: a yearly invoice's one month of the offer and the annual discount as one
	amount off the total, added to the referral's amount ERPNext copied from the Subscription (spec 043 Decisions 5
	and 8). An amount, not a line percent: a line's rate has two decimals, and lines priced in cents a m² lose up to
	half a percent when a percent is taken off each unit."""
	if not invoice.is_new() or invoice.get("amended_from") or not invoice.get("subscription"):
		return
	months = offer_subscription.get_months_per_invoice(invoice.subscription)
	if months == 1:
		return
	rows = [(item.item_code, flt(item.rate), flt(item.qty) / months) for item in invoice.items]
	discount = get_year_discount(rows, get_row_percents(invoice.subscription, invoice.from_date), months)
	invoice.additional_discount_percentage = 0
	invoice.apply_discount_on = invoice.get("apply_discount_on") or "Grand Total"
	invoice.discount_amount = flt(flt(invoice.get("discount_amount")) + discount, 2)


def get_annual_percent() -> float:
	return min(flt(frappe.db.get_single_value(SETTINGS, "annual_discount_percent")), 100)


def get_month_offer(rows: list[tuple[str, float, float]], percents: dict) -> float:
	"""What the first-invoice percents take off one month of (item code, rate, quantity) rows, line by line as the
	month's invoice takes them, so the free cut is the same rand on the month and on the year (spec 048)."""
	offer = 0.0
	for item_code, rate, qty in rows:
		if not percents.get(item_code):
			continue
		line = frappe._dict(rate=flt(rate))
		set_line_discount(line, percents[item_code])
		offer += flt(flt(rate) * qty, 2) - flt(line.rate * qty, 2)
	return flt(offer, 2)


def get_year_parts(rows: list[tuple[str, float, float]], percents: dict, months: int) -> dict:
	"""The working of a year's discount from one month's (item code, rate, quantity) rows (spec 048 Decision 2, the
	owner's order): the annual discount on all the months, then the first month's offer, the free first cut, in full.
	Each part is rounded to cents, as the screen shows it."""
	total = flt(sum(flt(flt(rate) * qty * months, 2) for _item, rate, qty in rows), 2)
	return {
		"total": total,
		"annualDiscount": flt(total * get_annual_percent() / 100, 2),
		"offerDiscount": get_month_offer(rows, percents),
	}


def get_year_discount(rows: list[tuple[str, float, float]], percents: dict, months: int) -> float:
	"""What comes off a year's invoice. Sign-up's amounts use the same parts, so the screen and the invoice agree."""
	parts = get_year_parts(rows, percents, months)
	return flt(parts["annualDiscount"] + parts["offerDiscount"], 2)


def set_line_discount(item, percent: float) -> None:
	"""The plan's rate is the list price of the line; ERPNext keeps a set rate unless a pricing rule applies."""
	price = flt(item.rate)
	item.price_list_rate = price
	item.discount_percentage = min(flt(percent), 100)
	item.discount_amount = flt(price * item.discount_percentage / 100, 2)
	item.rate = price - item.discount_amount


def add_line_discount(item, percent: float, share: float = 1.0) -> None:
	"""A second discount on a line that may already have one (the birthday month, spec 033), combined as
	1 - (1 - a)(1 - b) on the list price, like two offer discounts (decisions #76). Both percents are of the `share`
	of the line a visit costs (see get_line_share), so they combine before they are scaled to the line."""
	if not share:
		return
	already = flt(item.discount_percentage) / share
	if already:
		item.rate = flt(item.price_list_rate)
	set_line_discount(item, (100 - (100 - already) * (100 - percent) / 100) * share)


def clear_discounts(invoice, method=None) -> None:
	"""Sales Invoice after_insert: the first invoice took the discounts, so no later invoice does. An amendment is the
	same invoice again."""
	if not invoice.get("subscription") or invoice.get("amended_from"):
		return
	names = frappe.get_all(
		"Subscription Plan Detail",
		filters={"parent": invoice.subscription, "parenttype": "Subscription", FIELD: [">", 0]},
		pluck="name",
	)
	for name in names:
		frappe.db.set_value("Subscription Plan Detail", name, FIELD, 0, update_modified=False)


def get_offer_percents(campaign: str | None, deals: list[dict], package: dict, lines: list[dict]) -> dict:
	"""Item code to percent for the first invoice: the campaign's reward, then each deal, combined so two discounts on a
	line never pass 100% (decisions #76). Also the deals that need a person, as `todos`."""
	visit_items = get_visit_items(lines)
	# GreenCare inside the package line is named as its own item, so a GreenCare deal finds it
	extra = next((parts["extra_item"] for parts in map(package_parts.read, lines) if parts), None)
	items = [line["item_code"] for line in lines] + ([extra] if extra else [])
	percents, todos = {}, []
	# One free first cut, even when the reward and a deal both give it
	reward = frappe.db.get_value("Campaign", campaign, "custom_reward_type") if campaign else None
	deals = [deal for deal in deals if not (deal["type"] == "Free first cut" and reward == "Free first cut")]
	for share, targets in [get_reward_share(campaign, package, lines, visit_items)] + [
		get_deal_share(deal, package, items, visit_items, todos) for deal in deals
	]:
		for item in targets:
			percents[item] = 100 - (100 - percents.get(item, 0)) * (100 - share) / 100
	return {
		"percents": {item: flt(value, 4) for item, value in fold_extra(percents, lines).items() if value > 0},
		"todos": todos,
	}


def get_visit_items(lines: list[dict]) -> list[str]:
	"""The lines a visit costs: the package, not an add-on."""
	return [line["item_code"] for line in lines if package_parts.read(line)]


def fold_extra(percents: dict, lines: list[dict]) -> dict:
	"""A package row's percent is of its visit part (see get_line_share), so what a deal takes off the GreenCare
	inside the line is added to it in those units."""
	for line in lines:
		parts = package_parts.read(line)
		extra_percent = percents.pop(parts.get("extra_item"), 0) if parts else 0
		if extra_percent and parts["visit_amount"]:
			added = extra_percent * (parts["rate"] - parts["visit_amount"]) / parts["visit_amount"]
			percents[line["item_code"]] = percents.get(line["item_code"], 0) + added
	return percents


def get_line_percents(percents: dict, lines: list[dict]) -> dict:
	"""The percent off each whole line, as the invoice takes it: what a screen shows before there is a plan."""
	shares = {
		line["item_code"]: parts["visit_amount"] / parts["rate"]
		for line in lines
		if (parts := package_parts.read(line)) and parts["rate"]
	}
	return {item: percent * shares.get(item, 1) for item, percent in percents.items()}


def get_reward_share(campaign: str | None, package: dict, lines: list[dict], visit_items: list[str]) -> tuple:
	reward, value = frappe.db.get_value(
		"Campaign", campaign, ["custom_reward_type", "custom_reward_value"]
	) or (
		None,
		0,
	)
	if reward == "Free first cut":
		return 100 / package["visitsPerMonth"], visit_items
	if reward == "Discount %":
		return min(flt(value), 100), visit_items
	if reward == "Fixed price":
		total = sum(parts["visit_amount"] for parts in map(package_parts.read, lines) if parts)
		return (max(0, 100 - flt(value) / total * 100) if total else 0), visit_items
	return 0, []


def get_deal_share(deal: dict, package: dict, items: list[str], visit_items: list[str], todos: list) -> tuple:
	if deal.get("package") and deal["package"] != package["id"]:
		return 0, []
	if deal["type"] == "Free first cut":
		return 100 / package["visitsPerMonth"], visit_items
	if deal["type"] == "Percent off first month":
		return min(flt(deal["value"]), 100), items
	if deal["type"] == "Free add-on":
		target = get_add_on_line(deal["item"], items)
		if not target:
			todos.append(
				_('Give the deal "{0}" by hand: {1} is not on the plan.').format(deal["label"], deal["item"])
			)
		return 100, [target] if target else []
	if deal["type"] == "Coupon Code":
		todos.append(
			_('Apply coupon {0} ("{1}") to the first invoice by hand.').format(
				deal["couponCode"], deal["label"]
			)
		)
	return 0, []


def get_add_on_line(item: str, items: list[str]) -> str | None:
	"""The deal's item on the plan; a GreenCare deal matches the GreenCare size the lawn needs."""
	if item in items:
		return item
	if item in offer_catalogue.GREENCARE:
		return next((code for code in items if code in offer_catalogue.GREENCARE), None)
	return None


def set_offer_discounts(subscription: str, offer: dict) -> None:
	"""Sign-up: the percents on the subscription's rows, and a ToDo for each deal a person must give."""
	doc = frappe.get_doc("Subscription", subscription)
	for row in doc.plans:
		percent = offer["percents"].get(frappe.db.get_value("Subscription Plan", row.plan, "item"))
		if percent:
			frappe.db.set_value("Subscription Plan Detail", row.name, FIELD, percent, update_modified=False)
	for description in offer["todos"]:
		add_agent_todo("Subscription", subscription, f"{doc.party}: {description}")


def add_agent_todo(reference_type: str, reference_name: str, description: str) -> None:
	"""One ToDo for the Quote follow-up agent. Without an agent the work is logged, never lost."""
	agent = frappe.db.get_single_value(SETTINGS, "quote_follow_up_agent")
	if not agent:
		frappe.log_error(
			"Offer ToDo has no agent",
			_("{0} {1}: {2} Set Quote follow-up agent in Evergro Portal Settings.").format(
				reference_type, reference_name, description
			),
		)
		return
	frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": agent,
			"reference_type": reference_type,
			"reference_name": reference_name,
			"description": description,
			"assigned_by": "Administrator",
		}
	).insert(ignore_permissions=True)
