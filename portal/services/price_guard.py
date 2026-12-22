"""ERPNext keeps Item Prices up to date from quotes and invoices when Stock Settings says so: it writes a general price
for an item that has none, and overwrites the newest price of the customer. Neither may happen to a sold package Item or
a customer's own price (spec 070 Decision 6). ERPNext has no hook there, so its one writer is wrapped."""

import frappe
from erpnext.stock import get_item_details

from portal.services import package_options

WRAPPED = "is_wrapped_by_portal"


def apply() -> None:
	"""Safe to call often: before each request and job, and when a portal override loads."""
	writer = get_item_details.insert_item_price
	if getattr(writer, WRAPPED, False):
		return

	def insert_item_price(args):
		if not is_protected(args):
			writer(args)

	setattr(insert_item_price, WRAPPED, True)
	get_item_details.insert_item_price = insert_item_price


def is_protected(args) -> bool:
	if package_options.is_sold_item(args.get("item_code")):
		return True
	return bool(args.get("customer")) and bool(
		frappe.db.exists(
			"Item Price",
			{
				"item_code": args.get("item_code"),
				"price_list": args.get("price_list"),
				"customer": args.get("customer"),
			},
		)
	)
