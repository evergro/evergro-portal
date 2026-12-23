"""After staff verify a drawing that a sign-up was priced on (spec 029 Decision 10). The customer keeps the price they
accepted unless the checked drawing moves it by more than the limit; then the agent phones them and changes the
subscription's quantities by hand."""

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from portal.services import first_invoice_discount, package_options, pricing, property_quotation
from portal.services.area_pricing import VISITS_PER_MONTH
from portal.services.offer_pricing import ADD_ON_GROUP, PACKAGE_GROUP
from portal.services.visit_budget import VISITS_FIELD

# Within this many percent of the signed price nothing changes (decisions #13)
PRICE_CHANGE_LIMIT_PERCENT = 10


def check_verified_price(address, method=None) -> None:
	"""Address on_update: only when Verified by staff was just ticked."""
	if not address.custom_lawn_verified or not address.has_value_changed("custom_lawn_verified"):
		return
	for subscription in get_unstarted_subscriptions(address.name):
		check_subscription(frappe.get_doc("Subscription", subscription), address)


def get_unstarted_subscriptions(address: str) -> list[str]:
	"""Live subscriptions of the property that have raised no invoice yet."""
	names = frappe.get_all(
		"Subscription",
		filters={"custom_service_address": address, "status": ["!=", "Cancelled"]},
		pluck="name",
	)
	return [name for name in names if not frappe.db.exists("Sales Invoice", {"subscription": name})]


def check_subscription(subscription, address) -> None:
	rows = get_rows(subscription)
	package = next((row for row in rows if row["group"] == PACKAGE_GROUP), None)
	if not package or package_options.is_hand_priced(package["item"]):
		return
	signed = sum(row["amount"] for row in rows)
	try:
		verified = get_verified_total(address, package, rows)
	except property_quotation.PropertyNotPriced:
		description = _("Phone {0}: the verified drawing needs a quote by hand, signed up at R{1} a month.")
		first_invoice_discount.add_agent_todo(
			"Subscription", subscription.name, description.format(subscription.party, f"{signed:,.2f}")
		)
		return
	if signed and abs(verified - signed) / signed * 100 > PRICE_CHANGE_LIMIT_PERCENT:
		description = _("Phone {0}: verified price R{1}, signed up at R{2} a month.").format(
			subscription.party, f"{verified:,.2f}", f"{signed:,.2f}"
		)
		first_invoice_discount.add_agent_todo("Subscription", subscription.name, description)


def get_rows(subscription) -> list[dict]:
	"""Each plan row's item, group, quantity and monthly amount at the start date's prices."""
	rows = []
	for row in subscription.plans:
		item = frappe.db.get_value("Subscription Plan", row.plan, "item")
		rate = flt(
			pricing.get_plan_rate(
				row.plan,
				getdate(subscription.start_date or nowdate()),
				subscription.party,
				subscription.get("custom_service_address"),
			)
		)
		rows.append(
			{
				"item": item,
				"group": frappe.db.get_value("Item", item, "item_group"),
				"qty": row.qty,
				"visits": frappe.db.get_value("Subscription Plan", row.plan, VISITS_FIELD),
				"amount": rate * row.qty,
			}
		)
	return rows


def get_verified_total(address, package: dict, rows: list[dict]) -> float:
	"""The same package, frequency and add-ons priced on the checked drawing, through the one price path."""
	frequency = next(name for name, visits in VISITS_PER_MONTH.items() if visits == package["visits"])
	add_ons = [row["item"] for row in rows if row["group"] == ADD_ON_GROUP]
	definition = package_options.get_definition(package["item"])
	lines = property_quotation.get_lines(address, definition, frequency, add_ons)
	return flt(sum(line["qty"] * line["rate"] for line in lines), 2)
