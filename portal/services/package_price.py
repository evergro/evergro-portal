"""The one writer and reader of a customer's price for a property (spec 070 Decisions 6 to 11).

A standard Item Price in Standard Selling that names the customer and the property, dated. A sold package Item has no
general price, so a plan with no row is an error and never a guess."""

import frappe
from frappe import _
from frappe.utils import add_months, cint, flt, getdate, nowdate

from portal.services import package_options, package_parts, pricing

RATE_CARD, CUSTOM = "Rate card", "Custom"
DEFAULT_REVIEW_MONTHS = 12
FIELDS = [
	"name",
	"price_list_rate",
	"valid_from",
	"valid_upto",
	"custom_property",
	"custom_price_source",
	"custom_visit_amount",
	"custom_referral_base",
	"custom_extra_item",
]


class PackagePriceMissing(frappe.ValidationError):
	pass


class PriceAlreadyBilled(frappe.ValidationError):
	pass


def get_rows(item: str, customer: str, address: str | None, price_list: str) -> list[dict]:
	"""This customer's rows for this property, the newest start first. A row with no property serves only a plan with no
	service address, so one property is never billed at another's price."""
	rows = frappe.get_all(
		"Item Price",
		filters={"item_code": item, "price_list": price_list, "selling": 1, "customer": customer},
		fields=FIELDS,
		order_by="valid_from desc, creation desc",
	)
	return [row for row in rows if (row.custom_property or "") == (address or "")]


def find(
	item: str, customer: str, address: str | None, on_date=None, price_list: str = pricing.PRICE_LIST
) -> dict | None:
	day = getdate(on_date or nowdate())
	rows = get_rows(item, customer, address, price_list)
	return next((row for row in rows if pricing.is_valid(row, day)), None)


def get(
	item: str, customer: str, address: str | None, on_date=None, price_list: str = pricing.PRICE_LIST
) -> dict:
	row = find(item, customer, address, on_date, price_list)
	if not row:
		frappe.throw(
			_("There is no price for {0} for customer {1} at {2} on {3}. Add their Item Price first.").format(
				item, customer, address or _("no property"), getdate(on_date or nowdate())
			),
			PackagePriceMissing,
		)
	return row


def is_priced(plan: str, customer: str, address: str | None, on_date=None) -> bool:
	"""Whether the plan has a price to read. False only for a sold Item with no row: an invoice then fails, and
	everything else asks this first and leaves the amount out (spec 070 Decision 11)."""
	item = frappe.get_cached_value("Subscription Plan", plan, "item")
	return not package_options.is_sold_item(item) or bool(find(item, customer, address, on_date))


def is_subscription_priced(subscription, on_date=None, rows=None) -> bool:
	"""`rows` are plan rows not on the subscription yet (a preview of a change)."""
	day = on_date or get_reading_date(subscription)
	address = subscription.get("custom_service_address")
	# A row with a `line` is priced by that line
	return all(
		row.get("line") or is_priced(row.get("plan"), subscription.party, address, day)
		for row in (subscription.plans if rows is None else rows)
	)


def log_missing(subscription: str, what: str) -> None:
	frappe.log_error(
		title=f"No package price: {subscription}",
		message=f"{what} left out. Add the customer's Item Price for this property (spec 070).",
	)


def get_review_date():
	"""When staff look at a hand price again."""
	months = cint(frappe.db.get_single_value("Evergro Portal Settings", "price_review_months"))
	return add_months(nowdate(), months or DEFAULT_REVIEW_MONTHS)


def get_visit_share(row: dict) -> float:
	"""The part of the price a visit discount applies to: GreenCare is left out."""
	price = flt(row.price_list_rate)
	return flt(row.custom_visit_amount) / price if price else 0.0


def get_reading_date(subscription):
	"""The day a screen reads a plan's price: today, or the first day of a plan that has not started."""
	return max(getdate(), getdate(subscription.current_invoice_start or nowdate()))


def set_price(
	item: str,
	customer: str,
	address: str | None,
	rate: float,
	*,
	visit_amount: float,
	referral_base: float,
	extra_item: str | None = None,
	valid_from=None,
	reason: str = "",
	basis: str = "",
) -> str:
	"""Writes the price from `valid_from` (today by default). A row of the same day is corrected only while no invoice
	has used it. Returns the Item Price."""
	day = getdate(valid_from or nowdate())
	values = {
		"price_list_rate": flt(rate, 2),
		# A price with a reason was set by hand
		"custom_price_source": CUSTOM if reason else RATE_CARD,
		"custom_reason": reason,
		"custom_review_date": get_review_date() if reason else None,
		"custom_visit_amount": flt(visit_amount, 2),
		"custom_referral_base": flt(referral_base, 2),
		"custom_extra_item": extra_item,
		"note": basis,
	}
	rows = get_rows(item, customer, address, pricing.PRICE_LIST)
	# A price set to start later is from an earlier decision, which this one replaces
	for row in rows:
		if row.valid_from and getdate(row.valid_from) > day:
			change(row.name, item, customer, address, getdate(row.valid_from), values)
	same_day = next((row for row in rows if row.valid_from and getdate(row.valid_from) == day), None)
	if same_day:
		return change(same_day.name, item, customer, address, day, values)
	price = frappe.get_doc(
		{
			"doctype": "Item Price",
			"item_code": item,
			"price_list": pricing.PRICE_LIST,
			"uom": frappe.db.get_value("Item", item, "stock_uom"),
			"customer": customer,
			"custom_property": address,
			"valid_from": day,
			**values,
		}
	)
	price.flags.from_portal = True
	return price.insert(ignore_permissions=True).name


def change(name: str, item: str, customer: str, address: str | None, day, values: dict) -> str:
	assert_not_billed(item, customer, address, day)
	price = frappe.get_doc("Item Price", name)
	price.update(values)
	price.flags.from_portal = True
	price.save(ignore_permissions=True)
	return name


def get_price_start(plan_start):
	"""The day a new plan or change writes its price from: today, or earlier for a plan that started before today, so
	the first period it bills has a price."""
	return min(getdate(nowdate()), getdate(plan_start or nowdate()))


def set_from_line(line: dict, customer: str, address: str, valid_from) -> None:
	"""The quoted price of a sold Item's line becomes the customer's price. A line with no parts writes nothing."""
	parts = package_parts.read(line)
	if not parts or not package_options.is_sold_item(line["item_code"]):
		return
	set_price(
		line["item_code"],
		customer,
		address,
		line["rate"],
		visit_amount=parts["visit_amount"],
		referral_base=parts["referral_base"],
		extra_item=parts["extra_item"],
		valid_from=valid_from,
		reason=parts.get("reason") or "",
		basis=line.get(package_parts.BASIS_FIELD) or "",
	)


def assert_not_billed(item: str, customer: str, address: str | None, day) -> None:
	invoices = frappe.get_all(
		"Sales Invoice",
		filters={"customer": customer, "docstatus": 1, "from_date": [">=", day]},
		fields=["name", "subscription"],
	)
	for invoice in invoices:
		if not invoice.subscription or not frappe.db.exists(
			"Sales Invoice Item", {"parent": invoice.name, "item_code": item}
		):
			continue
		billed = frappe.db.get_value("Subscription", invoice.subscription, "custom_service_address")
		if (billed or "") == (address or ""):
			frappe.throw(
				_("Invoice {0} already used the price of {1} from {2}. Start the new price later.").format(
					invoice.name, item, day
				),
				PriceAlreadyBilled,
			)
