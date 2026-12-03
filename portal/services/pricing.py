"""The one reader of a selling price (spec 028 Decision 3). Every price the portal shows, quotes or bills comes from here:
the Standard Selling Item Price of the item, in the item's own stock unit, valid on the day, the newest start first.

Production has more than one price for some items (R237.50 per Month and per Visit; R0.58 per Square Meter for an
add-on sold per Month), so a reader that took the first row would show the wrong one."""

import frappe
from frappe.utils import flt, getdate, nowdate

PRICE_LIST = "Standard Selling"
# The unit of an add-on that is paid every month. Any other unit is a once-off price (spec 028, the clean-up)
MONTH = "Month"


def get_selling_rate(item_code: str, on_date=None, price_list: str = PRICE_LIST) -> float | None:
	"""The rate per stock unit valid on the day (today by default). None: no price, the office quotes."""
	price = get_selling_price(item_code, on_date, price_list)
	return flt(price.price_list_rate) if price else None


def get_selling_price(item_code: str, on_date=None, price_list: str = PRICE_LIST):
	day = getdate(on_date or nowdate())
	stock_uom = frappe.db.get_value("Item", item_code, "stock_uom")
	prices = frappe.get_all(
		"Item Price",
		filters={"item_code": item_code, "price_list": price_list, "selling": 1},
		fields=["price_list_rate", "uom", "valid_from", "valid_upto"],
		order_by="valid_from desc, creation desc",
	)
	# An Item Price saved without a unit is in the stock unit, as ERPNext reads it
	return next(
		(price for price in prices if (price.uom or stock_uom) == stock_uom and is_valid(price, day)), None
	)


def is_valid(price, day) -> bool:
	if price.valid_from and getdate(price.valid_from) > day:
		return False
	return not (price.valid_upto and getdate(price.valid_upto) < day)


def is_monthly(item_code: str) -> bool:
	"""An add-on whose unit is Month is paid every month; any other unit buys it once."""
	return frappe.db.get_value("Item", item_code, "stock_uom") == MONTH


def get_plan_rate(plan: str, on_date=None) -> float | None:
	"""The rate of a Based On Price List plan's item, read like every other price. None for a Fixed or Monthly Rate plan,
	and for an item with no price in its stock unit: an existing plan then bills as ERPNext reads it (spec 028 D1)."""
	determination, item, price_list = frappe.db.get_value(
		"Subscription Plan", plan, ["price_determination", "item", "price_list"]
	)
	if determination != "Based On Price List":
		return None
	price_list = price_list or PRICE_LIST
	if not frappe.db.exists("Item Price", {"item_code": item, "price_list": price_list}):
		# No price at all (a package line): 0, as ERPNext reads it, without its read check on the plan
		return 0.0
	return get_selling_rate(item, on_date, price_list)


def get_billed_rate(plan: str, qty: float = 1, customer: str | None = None, on_date=None) -> float:
	"""The rate the subscription invoice bills for one unit of a plan row: the portal's reader for a price list plan
	(as `overrides/subscription.py` bills it), else the plan's own cost, else ERPNext's first Item Price."""
	rate = get_plan_rate(plan, on_date)
	if rate is not None:
		return rate
	determination, cost, item, price_list = frappe.db.get_value(
		"Subscription Plan", plan, ["price_determination", "cost", "item", "price_list"]
	)
	if determination != "Based On Price List":
		return flt(cost)
	from erpnext.utilities.product import get_price

	# ERPNext's own read without its permission check: a guest's sign-up can run the referral sync
	group = frappe.db.get_value("Customer", customer, "customer_group") if customer else None
	price = get_price(item, price_list, group, None, qty)
	return flt(price.price_list_rate) if price else 0.0
