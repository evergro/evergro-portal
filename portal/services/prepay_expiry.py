"""A Pre-pay order that is still completely unpaid loses its discount (spec 050).

A daily job cancels the order and amends it at the quote's price, as staff would with **Amend**, and tells the customer
once, with the quote's link, where the full price can be paid (`prepay_balance`). Any sign of money, or of work already billed or delivered, leaves the order alone."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, nowdate
from frappe_paystack.utils import customer_emails
from frappe_paystack.utils.attempts import RETRYABLE_STATUSES, last_transaction, retire_request

from portal.services import billing_events
from portal.services.area_pricing import SETTINGS

ORDER = "Sales Order"
PAYMENT_LOG = "Paystack Payment Log"
ACCEPTED_ON = "custom_prepay_accepted_on"
# A log at any other status holds, or held, money Paystack took
UNPAID_LOG_STATUSES = ("Pending", "Failed")
UNPAID_REQUEST_STATUS = "Requested"


def remove_unpaid_discounts() -> None:
	"""Daily. One failure is logged and the others go on; an amended order is never picked up again."""
	# Before any order is touched, so a frappe_paystack without the switch stops the whole job
	get_skip_email_flag()
	for name in get_expired_orders():
		frappe.db.savepoint("prepay_expiry")
		try:
			remove_discount(name)
		except Exception:
			frappe.db.rollback(save_point="prepay_expiry")
			frappe.log_error(
				title=f"Pre-pay discount not removed: {name}", reference_doctype=ORDER, reference_name=name
			)


def get_expired_orders() -> list[str]:
	"""Pre-pay orders whose last day to pay has fully passed. 0 days switches the job off."""
	days = cint(frappe.db.get_single_value(SETTINGS, "prepay_unpaid_days"))
	if days <= 0:
		return []
	return frappe.get_all(
		ORDER,
		filters=[
			["docstatus", "=", 1],
			["status", "not in", ["Closed", "On Hold"]],
			["additional_discount_percentage", ">", 0],
			[ACCEPTED_ON, "is", "set"],
			[ACCEPTED_ON, "<", add_days(nowdate(), -days)],
		],
		pluck="name",
	)


def remove_discount(name: str) -> str | None:
	"""The amended order's name, or None when the order is left alone."""
	get_skip_email_flag()
	# Locks the order, so a payment cannot be booked against it while it is replaced
	frappe.db.get_value(ORDER, name, "name", for_update=True)
	order = frappe.get_doc(ORDER, name)
	if order.docstatus != 1 or is_billed_or_delivered(order) or has_any_payment(order):
		return None
	quotations = {row.prevdoc_docname for row in order.items if row.prevdoc_docname}
	statuses = {quote: frappe.db.get_value("Quotation", quote, "status") for quote in quotations}
	cancel_order(order)
	amended = make_amended_order(order)
	# Cancelling set the quote Open; unticked extras would now leave it Partially Ordered
	for quote, status in statuses.items():
		frappe.db.set_value("Quotation", quote, "status", status)
	is_emailed = tell_customer(amended, quotations)
	add_comments(order, amended, quotations, is_emailed)
	return amended.name


def is_billed_or_delivered(order) -> bool:
	"""A draft counts too: someone is working on it."""
	return bool(
		frappe.db.exists("Sales Invoice Item", {"sales_order": order.name, "docstatus": ["<", 2]})
		or frappe.db.exists("Delivery Note Item", {"against_sales_order": order.name, "docstatus": ["<", 2]})
	)


def has_any_payment(order) -> bool:
	return bool(
		flt(order.advance_paid)
		or has_payment_record(order)
		or has_paid_request(order)
		or has_paystack_money(order)
	)


def has_payment_record(order) -> bool:
	"""A Payment Entry or Journal Entry on the order, draft or submitted, or money received from the customer since
	acceptance that is not allocated to anything yet (an EFT booked on account)."""
	reference = {"reference_doctype": ORDER, "reference_name": order.name, "docstatus": ["<", 2]}
	journal = {"reference_type": ORDER, "reference_name": order.name, "docstatus": ["<", 2]}
	unallocated = {
		"payment_type": "Receive",
		"party_type": "Customer",
		"party": order.customer,
		"unallocated_amount": [">", 0],
		"posting_date": [">=", order.get(ACCEPTED_ON)],
		"docstatus": ["<", 2],
	}
	return bool(
		frappe.db.exists("Payment Entry Reference", reference)
		or frappe.db.exists("Journal Entry Account", journal)
		or frappe.db.exists("Payment Entry", unallocated)
	)


def get_requests(order) -> list:
	return frappe.get_all(
		"Payment Request",
		filters={"reference_doctype": ORDER, "reference_name": order.name, "docstatus": 1},
		fields=["name", "status"],
	)


def has_paid_request(order) -> bool:
	return any(request.status != UNPAID_REQUEST_STATUS for request in get_requests(order))


def has_paystack_money(order) -> bool:
	"""Money a log records, or money Paystack holds that no webhook told us about yet. Paystack is asked about each
	unpaid log; when it cannot be asked, the error stops this order and tomorrow's run tries again."""
	logs = frappe.get_all(
		PAYMENT_LOG,
		filters={"linked_doctype": ORDER, "linked_docname": order.name},
		fields=["name", "company", "status", "amount_paid", "payment_entry", "payment_reference"],
	)
	for log in logs:
		if log.status not in UNPAID_LOG_STATUSES or flt(log.amount_paid) or log.payment_entry:
			return True
		transaction = last_transaction(log)
		if transaction and transaction.get("status") not in RETRYABLE_STATUSES:
			return True
	return False


def cancel_order(order) -> None:
	"""frappe_paystack's own retiring first: it closes the old checkout links, and an open Payment Request would
	block the cancel."""
	for request in get_requests(order):
		retire_request(request.name)
	order.reload()
	order.flags.ignore_permissions = True
	order.cancel()


def make_amended_order(order):
	"""The same order with the quote's own discount, if it has one, in place of the Pre-pay discount."""
	amended = frappe.copy_doc(order)
	amended.update({"amended_from": order.name, "docstatus": 0, "status": "Draft", ACCEPTED_ON: None})
	quote = next((row.prevdoc_docname for row in order.items if row.prevdoc_docname), None)
	discount = (
		frappe.db.get_value(
			"Quotation",
			quote,
			["apply_discount_on", "additional_discount_percentage", "discount_amount"],
			as_dict=True,
		)
		or frappe._dict()
	)
	percent = flt(discount.additional_discount_percentage)
	amended.apply_discount_on = discount.apply_discount_on or order.apply_discount_on
	amended.additional_discount_percentage = percent
	amended.discount_amount = 0 if percent else flt(discount.discount_amount)
	# Rebuilt from the full total
	amended.set("payment_schedule", [])
	amended.flags.ignore_permissions = True
	amended.flags[get_skip_email_flag()] = True
	amended.insert()
	amended.submit()
	return amended


def get_skip_email_flag() -> str:
	"""frappe_paystack's switch that submits an order without its payment link email (spec 050)."""
	flag = getattr(customer_emails, "SKIP_EMAIL_FLAG", None)
	if not flag:
		frappe.throw(
			_("Update frappe_paystack: it cannot skip the order email (SKIP_EMAIL_FLAG is missing).")
		)
	return flag


def tell_customer(amended, quotations: set) -> bool:
	"""One message for one amendment, in the same savepoint: a failed run leaves neither."""
	name = next(iter(sorted(quotations)), None)
	return bool(name) and billing_events.send_prepay_lapsed(amended, frappe.get_doc("Quotation", name))


def add_comments(order, amended, quotations: set, is_emailed: bool) -> None:
	text = _(
		"The Pre-pay order {0} was still unpaid, so its discount was removed. It is cancelled and replaced by {1} "
		"at {2}."
	).format(order.name, amended.name, frappe.format_value(amended.grand_total, {"fieldtype": "Currency"}))
	text += " " + (
		_("The customer was emailed the quote link to pay the full price.")
		if is_emailed
		else _(
			"The customer was not emailed (no email address, or emails switched off): please contact them."
		)
	)
	amended.add_comment("Comment", text)
	for quote in quotations:
		frappe.get_doc("Quotation", quote).add_comment("Comment", text)
