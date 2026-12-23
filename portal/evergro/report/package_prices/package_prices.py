import frappe
from frappe import _
from frappe.utils import flt, getdate

from portal.services import rate_card, subscription_discount

STAFF_ROLES = ("System Manager", "Sales Manager")


def execute(filters: dict | None = None):
	"""One row for each running plan with a one-line package: what it pays, and what the rate card says today."""
	frappe.only_for(STAFF_ROLES)
	filters = frappe._dict(filters or {})
	rows = [
		get_row(plan, item)
		for plan in rate_card.get_running_plans()
		if (item := rate_card.get_sold_item(plan))
	]
	return get_columns(), [row for row in rows if is_wanted(row, filters)]


def get_row(subscription, item: str) -> dict:
	address = subscription.get("custom_service_address")
	price = rate_card.get_price(subscription, item)
	saved = frappe.get_doc("Item Price", price.name) if price else frappe._dict()
	card = rate_card.get_rate(address, item)
	has_both = price and card is not None
	return {
		"customer": subscription.party,
		# The link shows the customer's code (spec 022); the office knows people by name
		"customer_name": frappe.db.get_value("Customer", subscription.party, "customer_name"),
		"property": frappe.db.get_value("Address", address, "address_line1") if address else None,
		"item": item,
		"price": price.price_list_rate if price else None,
		"rate_card": card,
		"difference": flt(price.price_list_rate - card, 2) if has_both else None,
		"source": saved.custom_price_source or _("No price"),
		"reason": saved.custom_reason,
		"set_by": saved.modified_by,
		"review_date": saved.custom_review_date,
		"is_review_overdue": is_overdue(saved.custom_review_date),
		"discount": get_discount_text(subscription),
		"next_invoice": subscription.current_invoice_start,
		"subscription": subscription.name,
	}


def is_overdue(review_date) -> bool:
	return bool(review_date) and getdate(review_date) < getdate()


def get_discount_text(subscription) -> str:
	percent = flt(subscription.get(subscription_discount.PERCENT))
	amount = flt(subscription.get(subscription_discount.AMOUNT))
	parts = [f"{percent:g}%"] if percent else []
	if amount:
		parts.append(_("R{0} a month").format(f"{amount:,.2f}"))
	return " + ".join(parts)


def is_wanted(row: dict, filters: dict) -> bool:
	return (
		(not filters.source or row["source"] == filters.source)
		and (not filters.differs or bool(row["difference"]))
		and (not filters.review_overdue or row["is_review_overdue"])
	)


def get_columns() -> list[dict]:
	columns = [
		("customer", _("Customer"), "Link", "Customer", 100),
		("customer_name", _("Name"), "Data", None, 160),
		("property", _("Property"), "Data", None, 165),
		("item", _("Item"), "Link", "Item", 220),
		("price", _("Price a month"), "Currency", None, 120),
		("rate_card", _("Rate card today"), "Currency", None, 130),
		("difference", _("Difference"), "Currency", None, 110),
		("source", _("Source"), "Data", None, 95),
		("reason", _("Reason"), "Data", None, 200),
		("set_by", _("Set by"), "Link", "User", 150),
		("review_date", _("Review date"), "Date", None, 110),
		("discount", _("Agreed discount"), "Data", None, 130),
		("next_invoice", _("Next invoice"), "Date", None, 110),
		("subscription", _("Subscription"), "Link", "Subscription", 170),
	]
	return [
		{"fieldname": name, "label": label, "fieldtype": kind, "options": options, "width": width}
		for name, label, kind, options, width in columns
	]
