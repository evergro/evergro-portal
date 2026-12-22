"""A property's plan in both shapes, so one line can be compared with the many rows it replaces (spec 070)."""

import frappe
from frappe.utils import flt

from portal.patches import seed_visit_tasks
from portal.services import (
	offer_catalogue,
	offer_subscription,
	package_option_seed,
	package_options,
	package_price,
	property_quotation,
	visit_tasks,
)
from portal.services.offer_pricing import ADD_ON_GROUP
from portal.tests.test_offer_subscription import make_priced_property
from portal.tests.test_property_plan import clear_subscriptions

PACKAGES = ("PKG-ESSENTIAL", "PKG-STANDARD", "PKG-PREMIUM")
FREQUENCIES = ("Weekly", "Fortnightly")


def setup_sold_items() -> None:
	package_option_seed.seed()
	# Visits copy these; only an item with none gets them, as the patch does
	for item, tasks in seed_visit_tasks.TASKS.items():
		if frappe.db.exists("Item", item) and not visit_tasks.get_item_tasks(item):
			for index, task in enumerate(tasks, start=1):
				frappe.get_doc(
					{
						"doctype": visit_tasks.TASK,
						"parent": item,
						"parenttype": "Item",
						"parentfield": visit_tasks.ITEM_FIELD,
						"idx": index,
						"task": task,
					}
				).db_insert()
	company = frappe.defaults.get_global_default("company")
	frappe.db.set_value("Company", company, "custom_default_target_hourly_rate", 200)


def make_property(line: str, email: str = "one-line@example.com") -> tuple[str, str]:
	customer, address = make_priced_property(email, line)
	clear_subscriptions(address)
	frappe.db.delete("Item Price", {"customer": customer, "custom_property": address})
	return customer, address


def get_old_lines(address: str, package: str, frequency: str) -> list[dict]:
	"""The rows of a package before one line: the package row at no price, a row for each slice, GreenCare and the
	call-out top-up in cents. Old quotes and live subscriptions still have this shape."""
	doc = frappe.get_doc("Address", address)
	prices = property_quotation.get_property_prices(doc, frequency)
	row = next(entry for entry in prices["packages"] if entry["id"] == package)
	visits = row["visitsPerMonth"]
	lines = [property_quotation.make_line(package, visits, 0)]
	lines += [
		property_quotation.make_line(line["item"], line["quantity"] * visits, line["rate"])
		for line in row["lines"]
	]
	if row["monthlyExtraItem"]:
		lines.append(property_quotation.make_line(row["monthlyExtraItem"], 1, row["monthlyExtra"]))
	top_up = round((row["perVisit"] - sum(line["amount"] for line in row["lines"])) * 100)
	if top_up > 0:
		lines.append(property_quotation.make_line(offer_catalogue.CALL_OUT_ITEM, top_up * visits, 0.01))
	return lines


def get_parts(lines: list[dict]) -> dict:
	"""What one price row must hold to stand for these rows."""
	group = frappe.db.get_single_value("Evergro Portal Settings", "referral_item_group")
	month = {
		line["item_code"]: flt(flt(line["rate"], 2) * line["qty"], 2)
		for line in lines
		if frappe.db.get_value("Item", line["item_code"], "item_group") != ADD_ON_GROUP
	}
	greencare = next((item for item in month if item in offer_catalogue.GREENCARE), None)
	return {
		"rate": flt(sum(month.values()), 2),
		"visit_amount": flt(sum(month.values()) - month.get(greencare, 0), 2),
		"referral_base": flt(
			sum(
				amount
				for item, amount in month.items()
				if frappe.db.get_value("Item", item, "item_group") == group
			),
			2,
		),
		"extra_item": greencare,
	}


def make_old_plan(customer: str, address: str, package: str, frequency: str) -> str:
	lines = get_old_lines(address, package, frequency)
	return make_plan(customer, address, lines)


def make_line_plan(customer: str, address: str, package: str, frequency: str) -> str:
	item = package_options.get_sold_item(package, frequency)
	parts = get_parts(get_old_lines(address, package, frequency))
	package_price.set_price(item, customer, address, parts.pop("rate"), **parts)
	return make_plan(customer, address, [{"item_code": item, "qty": 1}])


def make_plan(customer: str, address: str, lines: list[dict]) -> str:
	start = offer_subscription.get_start_dates(address, 1)[0]
	return offer_subscription.make_subscription(customer, address, lines, start)["subscription"]


def make_invoice(subscription: str):
	doc = frappe.get_doc("Subscription", subscription)
	invoice = doc.create_invoice(posting_date=doc.current_invoice_start)
	return frappe.get_doc("Sales Invoice", invoice.name)
