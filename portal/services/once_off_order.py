"""A once-off add-on bought at sign-up, such as the clean-up before the first cut (spec 029 Decision 9).

A subscription bills every month, so once-off work is a standard Sales Order delivered on the first visit day. A daily
job makes and submits its Sales Invoice on that day, due that day."""

from contextlib import contextmanager

import frappe
from erpnext.selling.doctype.sales_order.sales_order import make_sales_invoice
from frappe.utils import getdate, nowdate

from portal.services import pricing
from portal.services.offer_pricing import ADD_ON_GROUP


@contextmanager
def as_system_user():
	"""ERPNext's item details check Item read rights with no way to skip them, and sign-up runs as Guest. Only the
	order's own insert and submit run as Administrator, every value in it already checked (decisions #78)."""
	user = frappe.session.user
	frappe.set_user("Administrator")
	try:
		yield
	finally:
		frappe.set_user(user)


def make_order(customer: str, address: str, lines: list[dict], delivery_date) -> str:
	"""The once-off lines of a sign-up at the price on the screen, submitted, delivered at the property."""
	with as_system_user():
		return insert_order(customer, address, lines, delivery_date)


def insert_order(customer: str, address: str, lines: list[dict], delivery_date) -> str:
	order = frappe.get_doc(
		{
			"doctype": "Sales Order",
			"customer": customer,
			"order_type": "Sales",
			"transaction_date": nowdate(),
			"delivery_date": getdate(delivery_date),
			"selling_price_list": pricing.PRICE_LIST,
			"shipping_address_name": address,
			"items": [
				{
					"item_code": line["item_code"],
					"qty": line["qty"],
					"rate": line["rate"],
					"description": line["description"],
					"delivery_date": getdate(delivery_date),
				}
				for line in lines
			],
		}
	)
	order.insert()
	order.submit()
	return order.name


def get_due_orders() -> list[str]:
	"""Submitted, not yet billed orders whose day has come and that hold only once-off add-ons. An office order for the
	same work is billed the same way (decisions #77)."""
	orders = frappe.get_all(
		"Sales Order",
		filters={
			"docstatus": 1,
			"per_billed": 0,
			"status": ["!=", "Closed"],
			"delivery_date": ["<=", nowdate()],
		},
		pluck="name",
	)
	return [order for order in orders if is_once_off_order(order)]


def is_once_off_order(order: str) -> bool:
	items = frappe.get_all("Sales Order Item", filters={"parent": order}, pluck="item_code")
	return bool(items) and all(
		frappe.db.get_value("Item", item, "item_group") == ADD_ON_GROUP and not pricing.is_monthly(item)
		for item in items
	)


def invoice_due_orders() -> None:
	"""Daily. One failure is logged and the others go on; a billed order is never invoiced twice."""
	for order in get_due_orders():
		frappe.db.savepoint("once_off_invoice")
		try:
			make_invoice(order)
		except Exception:
			frappe.db.rollback(save_point="once_off_invoice")
			frappe.log_error(
				title=f"Once-off order not invoiced: {order}",
				reference_doctype="Sales Order",
				reference_name=order,
			)


def make_invoice(order: str) -> str:
	invoice = make_sales_invoice(order, ignore_permissions=True)
	invoice.posting_date = nowdate()
	invoice.set_posting_time = 1
	invoice.due_date = nowdate()
	invoice.set("payment_schedule", [])
	invoice.append("payment_schedule", {"due_date": nowdate(), "invoice_portion": 100})
	invoice.flags.ignore_permissions = True
	invoice.insert()
	invoice.submit()
	return invoice.name
