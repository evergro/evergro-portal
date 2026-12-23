"""Raising prices from a day (spec 070 Phase 6): what every price becomes, and writing it.

With no scope the rate card rises, and each Rate card customer is worked out again from the new card and their drawing.
With a scope only those customers rise, on the same sums, and the card stays. New prices are dated rows, so nothing
happens on the day itself: the first period that starts on or after it reads them."""

import frappe
from frappe import _
from frappe.utils import flt, getdate
from frappe.utils.nestedset import get_descendants_of

from portal.services import (
	area_rates,
	offer_catalogue,
	package_options,
	package_parts,
	package_price,
	pricing,
	rate_card,
)
from portal.services.offer_pricing import ADD_ON_GROUP

# `only_customer_group`, because Frappe fills a field called customer_group from the site's default
SCOPE_FIELDS = ("item", "frequency", "only_customer_group", "route_zone")
# A rate has whole cents, so a change is never exactly the percent. Further off than this, staff look at it
FLAG_POINTS = 1.0


def is_for_everyone(doc) -> bool:
	return not any(doc.get(field) for field in SCOPE_FIELDS)


def raise_price(rate: float, percent: float) -> float:
	return flt(flt(rate) * (1 + flt(percent) / 100), 2)


def raise_minimum(rate: float, percent: float) -> float:
	"""The minimum for a visit is a round figure: whole rand."""
	return float(round(flt(rate) * (1 + flt(percent) / 100)))


def get_new_card(doc) -> dict:
	"""The rate card of the day with the increase on it."""
	card = area_rates.get_card(doc.effective_date)
	for row in card["rows"]:
		row["rate"] = None if row["rate"] is None else raise_price(row["rate"], doc.percent)
	if doc.include_minimum:
		card["minimums"] = {name: raise_minimum(rate, doc.percent) for name, rate in card["minimums"].items()}
	return card


def get_general_price(item: str, on) -> dict | None:
	"""The price everyone pays for the item, as the bill reads it: in its own unit, else per m²."""
	price = pricing.get_selling_price(item, on)
	if not price and item in pricing.AREA_ADD_ONS:
		price = pricing.get_selling_price(item, on, uom=pricing.SQUARE_METRE)
	return price


def get_rate_rows(doc) -> list[dict]:
	"""Every general price that rises. None for a scope: those prices are everybody's."""
	if not is_for_everyone(doc):
		return []
	items = [row["item"] for row in area_rates.get_rate_rows()]
	if doc.include_add_ons:
		filters = {"item_group": ADD_ON_GROUP, "disabled": 0}
		items += frappe.get_all("Item", filters=filters, pluck="name", order_by="name asc")
	# Hedge trim is a slice and an add-on
	unique = list(dict.fromkeys(items))
	rows = [get_rate_row(item, doc) for item in unique if get_general_price(item, doc.effective_date)]
	return rows + (get_minimum_rows(doc) if doc.include_minimum else [])


def get_rate_row(item: str, doc) -> dict:
	price = get_general_price(item, doc.effective_date)
	name, unit = frappe.db.get_value("Item", item, ["item_name", "stock_uom"])
	return {
		"item": item,
		"item_name": name,
		"uom": price.uom or unit,
		"old_rate": flt(price.price_list_rate),
		"new_rate": raise_price(price.price_list_rate, doc.percent),
	}


def get_minimum_rows(doc) -> list[dict]:
	rows = []
	for frequency, item in area_rates.MINIMUM_ITEMS.items():
		rate = area_rates.get_minimum_visit(frequency, doc.effective_date)
		if rate and frappe.db.exists("Item", item):
			name, unit = frappe.db.get_value("Item", item, ["item_name", "stock_uom"])
			new = raise_minimum(rate, doc.percent)
			rows.append({"item": item, "item_name": name, "uom": unit, "old_rate": rate, "new_rate": new})
	return rows


def get_preview(doc) -> dict:
	"""`rates`, `customers` who will pay another price, and `not_changed` with the reason."""
	rates = get_rate_rows(doc)
	raised = {row["item"]: row["new_rate"] for row in rates}
	card = get_new_card(doc)
	rows = [get_customer_row(plan, doc, card, raised) for plan in rate_card.get_running_plans()]
	rows = [row for row in rows if row]
	return {
		"rates": rates,
		"customers": [row for row in rows if row["new_month"] != row["old_month"]],
		"not_changed": [row for row in rows if row["new_month"] == row["old_month"]],
	}


def is_in_scope(subscription, doc) -> bool:
	item = rate_card.get_sold_item(subscription)
	address = subscription.get("custom_service_address")
	if doc.item and doc.item != item:
		return False
	if doc.frequency and doc.frequency != package_options.get_frequency(item):
		return False
	if doc.route_zone and doc.route_zone != frappe.db.get_value("Address", address, "custom_route_zone"):
		return False
	if doc.only_customer_group:
		group = frappe.db.get_value("Customer", subscription.party, "customer_group")
		groups = get_descendants_of("Customer Group", doc.only_customer_group, ignore_permissions=True)
		return group in (doc.only_customer_group, *groups)
	return True


def get_customer_row(subscription, doc, card: dict, raised: dict) -> dict | None:
	if not is_in_scope(subscription, doc):
		return None
	item = rate_card.get_sold_item(subscription)
	price = find_price(subscription, item, doc.effective_date) if item else None
	parts, note = get_new_parts(subscription, item, price, doc, card)
	old_price = flt(price.price_list_rate) if price else 0
	new_price = parts["rate"] if parts else old_price
	others = get_other_rows(subscription, doc.effective_date, raised)
	old_month, new_month = flt(old_price + others[0], 2), flt(new_price + others[1], 2)
	percent = flt((new_month - old_month) / old_month * 100, 2) if old_month else 0
	# A plan of several rows rises row by row, not by the percent. A price left on purpose is not flagged
	is_priced = bool(parts) or (not item and new_month != old_month)
	return {
		"subscription": subscription.name,
		"customer": subscription.party,
		"customer_name": frappe.db.get_value("Customer", subscription.party, "customer_name"),
		"item": item,
		"source": price.custom_price_source if price else None,
		"old_price": old_price,
		"new_price": new_price,
		"old_month": old_month,
		"new_month": new_month,
		"percent": percent,
		"is_flagged": int(is_priced and abs(percent - flt(doc.percent)) > FLAG_POINTS),
		"note": note,
	}


def find_price(subscription, item: str, on) -> dict | None:
	return package_price.find(item, subscription.party, subscription.get("custom_service_address"), on)


def get_new_parts(subscription, item, price, doc, card) -> tuple[dict | None, str]:
	"""(the new package price with its parts, or None), and what staff should know about it."""
	reason = get_reason_to_leave(subscription, item, price, doc)
	if reason:
		return None, reason
	if price.custom_price_source == package_price.CUSTOM:
		return get_raised_parts(price, doc.percent), _("Custom price, raised by the percent")
	package = rate_card.get_package(subscription.custom_service_address, item, card)
	if not package:
		return None, _("The rate card has no price for this property: check its drawing")
	return package_parts.get_parts(package), ""


def get_reason_to_leave(subscription, item, price, doc) -> str:
	if not item:
		return _("Not a one-line package. Move the plan first")
	if not price:
		return _("The package has no price")
	if subscription.cancel_at_period_end:
		return _("The plan is ending")
	if subscription.get("custom_pending_change"):
		return _("A plan change is waiting to start")
	if price.custom_price_source == package_price.CUSTOM and not doc.raise_custom_prices:
		saved = frappe.db.get_value("Item Price", price.name, ["custom_reason", "custom_review_date"])
		return _("Custom price: {0} (review {1})").format(saved[0] or "", saved[1] or _("not set"))
	rows = package_price.get_rows(
		item, subscription.party, subscription.get("custom_service_address"), pricing.PRICE_LIST
	)
	if any(row.valid_from and getdate(row.valid_from) >= getdate(doc.effective_date) for row in rows):
		return _("A price is already set from that day or later")
	return ""


def get_raised_parts(price, percent: float) -> dict:
	"""A hand price and its parts, all by the same percent."""
	return {
		"rate": raise_price(price.price_list_rate, percent),
		"visit_amount": raise_price(price.custom_visit_amount, percent),
		"referral_base": raise_price(price.custom_referral_base, percent),
		"extra_item": price.custom_extra_item,
	}


def get_other_rows(subscription, on, raised: dict) -> tuple[float, float]:
	"""What the plan's rows that are not a one-line package bill a month, now and with the general prices raised."""
	old = new = 0.0
	for row in subscription.plans:
		plan = frappe.get_cached_doc("Subscription Plan", row.plan)
		if package_options.is_sold_item(plan.item):
			continue
		rate = pricing.get_billed_rate(row.plan, row.qty, subscription.party, on)
		is_general = (
			plan.price_determination == "Based On Price List"
			and (plan.price_list or pricing.PRICE_LIST) == pricing.PRICE_LIST
		)
		is_raised = is_general and plan.item in raised and rate
		old += flt(flt(rate, 2) * row.qty, 2)
		new += flt(flt(raised[plan.item] if is_raised else rate, 2) * row.qty, 2)
	return old, new


def assert_no_later_rates(doc) -> None:
	"""A general price that already starts on or after the day would win over the increase."""
	for row in doc.rates:
		later = frappe.db.exists(
			"Item Price",
			{
				"item_code": row.item,
				"price_list": pricing.PRICE_LIST,
				"customer": ["is", "not set"],
				"valid_from": [">=", doc.effective_date],
			},
		)
		if later:
			frappe.throw(
				_("{0} already has a price that starts on {1} or later: {2}. Remove it first.").format(
					row.item, doc.effective_date, later
				)
			)


def write(doc) -> None:
	"""Writes every dated price and names it on its row, so cancelling can take back exactly these."""
	card = get_new_card(doc)
	for row in doc.rates:
		row.db_set("item_price", write_rate(row, doc))
	for row in doc.customers:
		if row.is_included and row.new_price != row.old_price:
			row.db_set("item_price", write_customer_price(row, doc, card))


def write_rate(row, doc) -> str:
	if row.uom == pricing.SQUARE_METRE:
		# An older item may have a price per m² without listing the unit, and ERPNext then refuses the new price
		offer_catalogue.add_square_metre_unit(row.item)
	return (
		frappe.get_doc(
			{
				"doctype": "Item Price",
				"item_code": row.item,
				"price_list": pricing.PRICE_LIST,
				"uom": row.uom,
				"price_list_rate": row.new_rate,
				"valid_from": doc.effective_date,
				"note": get_basis(doc),
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


def get_basis(doc) -> str:
	return _("{0}: {1}% from {2}").format(doc.name, f"{flt(doc.percent):g}", doc.effective_date)


def write_customer_price(row, doc, card: dict) -> str:
	subscription = frappe.get_doc("Subscription", row.subscription)
	price = find_price(subscription, row.item, doc.effective_date)
	parts, _note = get_new_parts(subscription, row.item, price, doc, card)
	reason = ""
	if price.custom_price_source == package_price.CUSTOM:
		reason = frappe.db.get_value("Item Price", price.name, "custom_reason") or get_basis(doc)
	return package_price.set_price(
		row.item,
		row.customer,
		subscription.get("custom_service_address"),
		parts["rate"],
		visit_amount=parts["visit_amount"],
		referral_base=parts["referral_base"],
		extra_item=parts["extra_item"],
		valid_from=doc.effective_date,
		reason=reason,
		basis=get_basis(doc),
	)


def take_back(doc) -> list[str]:
	"""Deletes the prices this increase wrote. One an invoice used, or that somebody changed since, stays and is named."""
	kept = []
	for row in [*doc.rates, *doc.customers]:
		price = (
			frappe.db.get_value("Item Price", row.item_price, "price_list_rate") if row.item_price else None
		)
		if price is None:
			continue
		written = row.new_rate if row.doctype == "Price Increase Rate" else row.new_price
		if flt(price, 2) != flt(written, 2) or is_used(row.item, row.get("customer"), doc.effective_date):
			kept.append(row.item_price)
			continue
		name = row.item_price
		row.db_set("item_price", None)
		frappe.delete_doc("Item Price", name, ignore_permissions=True)
	return kept


def is_used(item: str, customer: str | None, day) -> bool:
	"""Whether a plan's invoice for a period from the day on bills the item."""
	invoice, line = frappe.qb.DocType("Sales Invoice"), frappe.qb.DocType("Sales Invoice Item")
	query = (
		frappe.qb.from_(invoice)
		.join(line)
		.on(line.parent == invoice.name)
		.select(invoice.name)
		.where((invoice.docstatus == 1) & (invoice.from_date >= day) & (line.item_code == item))
		.limit(1)
	)
	return bool((query.where(invoice.customer == customer) if customer else query).run())
