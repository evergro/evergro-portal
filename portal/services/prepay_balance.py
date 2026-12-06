"""Paying the order that replaced an unpaid Pre-pay order, from the same quote page (spec 050).

The whole full price is paid, not a deposit. A link is made only when the customer presses **Pay**, and an open one is
reused, so loading the page or running the daily job again makes nothing."""

from urllib.parse import urlparse

import frappe
from frappe import _
from frappe.utils import flt
from frappe_paystack.api import get_payable_amount, make_payment_link_for_owner
from frappe_paystack.utils.attempts import is_retirable, pending_logs, retire_request

from portal.services import amendments, once_off_order

ORDER = "Sales Order"
ACCEPTED_ON = "custom_prepay_accepted_on"


class NothingToPay(frappe.ValidationError):
	pass


def get_lapsed_order(quotation: str):
	"""The quote's order that lost the Pre-pay discount and still has money to pay, else None."""
	name = frappe.db.get_value(
		"Sales Order Item", {"prevdoc_docname": quotation, "docstatus": 1}, "parent", order_by="creation desc"
	)
	if not name or not has_lapsed_prepay(name):
		return None
	# A staff Amend after the lapse is the one to pay (spec 053)
	name = amendments.get_latest_version(ORDER, name)
	order = frappe.get_doc(ORDER, name)
	# A billed order is paid through its invoice
	is_billed = frappe.db.exists("Sales Invoice Item", {"sales_order": name, "docstatus": 1})
	if order.status in ("Closed", "On Hold") or is_billed or flt(get_payable_amount(order), 2) <= 0:
		return None
	return order


def has_lapsed_prepay(order: str) -> bool:
	"""The daily job clears the Pre-pay date on the order it makes, and a staff **Amend** keeps it. So: an order without
	the date that was amended, however many times, from one with it."""
	accepted_on, previous = frappe.db.get_value(ORDER, order, [ACCEPTED_ON, "amended_from"])
	if accepted_on:
		return False
	while previous:
		accepted_on, previous = frappe.db.get_value(ORDER, previous, [ACCEPTED_ON, "amended_from"])
		if accepted_on:
			return True
	return False


def get_balance(quotation: str) -> float | None:
	order = get_lapsed_order(quotation)
	return flt(get_payable_amount(order), 2) if order else None


def pay(quotation: str) -> dict:
	"""The checkout for the whole balance. The caller has checked who may pay this quote."""
	order = get_lapsed_order(quotation)
	if order:
		# Two taps wait for each other
		frappe.db.get_value(ORDER, order.name, "name", for_update=True)
		with once_off_order.as_system_user():
			close_expired_links(order.name)
		url = make_payment_link_for_owner(order)
		if url:
			return {"url": urlparse(url).path}
	frappe.throw(_("There is nothing left to pay on this quote."), NothingToPay)


def close_expired_links(order: str) -> None:
	"""frappe_paystack hands an open request's old link out again, also after the link expired. Such a request is
	retired, unless Paystack may still be taking its money, so a new link can be made."""
	filters = {"reference_doctype": ORDER, "reference_name": order, "docstatus": 1, "status": "Requested"}
	for request in frappe.get_all("Payment Request", filters=filters, fields=["name", "status"]):
		logs = pending_logs(request.name)
		is_expired = logs and all(
			frappe.get_doc("Paystack Payment Log", log.name).is_expired() for log in logs
		)
		if is_expired and is_retirable(request):
			retire_request(request.name)
