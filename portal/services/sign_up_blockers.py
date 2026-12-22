"""Why an unpaid sign-up must not be cancelled (spec 064 Phase 3). Every doubt is a reason to leave it alone."""

import frappe
from frappe.utils import add_to_date, flt, get_datetime, now_datetime
from frappe_paystack.utils.attempts import RETRYABLE_STATUSES, last_transaction
from frappe_paystack.utils.card_charge import has_unbooked_charge
from frappe_paystack.utils.late_fee_amendment import is_unpaid
from frappe_paystack.utils.overdue_collection import LINK_IN_USE_MINUTES

from portal.services import once_off_order, sign_up_lock
from portal.services.properties import RUNNING_STATUSES

# STAFF: someone here has worked on it, so a person decides. PAYMENT: money may be on its way, so wait
STAFF, PAYMENT, GONE = "staff", "payment", "gone"
PAYMENT_LOG = "Paystack Payment Log"
UNPAID_LOG_STATUSES = ("Pending", "Failed")
# The sign-up makes its own once-off order within one request
SIGN_UP_MINUTES = 10


def get_blocker(customer: str) -> str | None:
	if not is_open_sign_up(customer):
		return GONE
	if has_money_record(customer):
		return PAYMENT
	if has_staff_work(customer):
		return STAFF
	return PAYMENT if has_money_on_its_way(customer) else None


def is_open_sign_up(customer: str) -> bool:
	disabled = frappe.db.get_value("Customer", customer, "disabled")
	return disabled == 0 and sign_up_lock.is_sign_up_unpaid(customer)


def has_money_record(customer: str) -> bool:
	"""A saved card, or a payment staff or Paystack booked, a draft one included."""
	return bool(
		frappe.db.exists("Paystack Customer Authorization", {"customer": customer})
		or frappe.db.exists(
			"Payment Entry", {"party_type": "Customer", "party": customer, "docstatus": ["<", 2]}
		)
	)


def get_subscriptions(customer: str) -> list:
	return frappe.get_all(
		"Subscription",
		filters={"party_type": "Customer", "party": customer},
		fields=[
			"name",
			"status",
			"creation",
			"cancel_at_period_end",
			"custom_paused_from",
			"custom_pending_change_from",
		],
		order_by="creation desc",
	)


def get_sign_up_subscription(customer: str):
	"""The one running plan the sign-up made, or None when staff have changed the plans."""
	running = [row for row in get_subscriptions(customer) if row.status in RUNNING_STATUSES]
	if len(running) != 1:
		return None
	row = running[0]
	changed = row.cancel_at_period_end or row.custom_paused_from or row.custom_pending_change_from
	return None if changed else row


def has_staff_work(customer: str) -> bool:
	subscription = get_sign_up_subscription(customer)
	if not subscription:
		return True
	if frappe.db.exists("Service Visit", {"customer": customer}):
		return True
	if frappe.db.exists(
		"Journal Entry Account", {"party_type": "Customer", "party": customer, "docstatus": ["<", 2]}
	):
		return True
	own_orders = get_sign_up_orders(customer, subscription)
	if set(get_live_documents("Sales Order", customer)) - set(own_orders):
		return True
	return bool(set(get_live_documents("Sales Invoice", customer)) - set(get_own_invoices(customer)))


def get_live_documents(doctype: str, customer: str) -> list[str]:
	"""Drafts and submitted ones."""
	return frappe.get_all(doctype, filters={"customer": customer, "docstatus": ["<", 2]}, pluck="name")


def get_sign_up_orders(customer: str, subscription) -> list[str]:
	"""The once-off work bought with the sign-up: made by the system in the same moment as its plan."""
	rows = frappe.get_all(
		"Sales Order",
		filters={"customer": customer, "docstatus": 1, "owner": "Administrator"},
		fields=["name", "creation"],
		order_by="creation asc",
	)
	latest = add_to_date(get_datetime(subscription.creation), minutes=SIGN_UP_MINUTES)
	return [
		row.name
		for row in rows
		if get_datetime(subscription.creation) <= get_datetime(row.creation) <= latest
		and once_off_order.is_once_off_order(row.name)
	]


def get_own_invoices(customer: str) -> list[str]:
	"""The submitted invoices the sign-up itself causes: its plan's, and its once-off order's."""
	subscription = get_sign_up_subscription(customer)
	if not subscription:
		return []
	orders = get_sign_up_orders(customer, subscription)
	of_orders = frappe.get_all(
		"Sales Invoice Item", filters={"sales_order": ["in", orders or [""]]}, pluck="parent"
	)
	invoices = frappe.get_all(
		"Sales Invoice",
		filters={"customer": customer, "docstatus": 1, "is_return": 0},
		fields=["name", "subscription"],
		order_by="creation asc",
	)
	return [row.name for row in invoices if row.subscription == subscription.name or row.name in of_orders]


def get_payment_logs(customer: str) -> list:
	"""Every Payment Log that could take this customer's money: the card check, invoices, orders and reminders."""
	invoices = frappe.get_all("Sales Invoice", filters={"customer": customer}, pluck="name")
	references = {
		"Customer": [customer],
		"Sales Invoice": invoices,
		"Sales Order": frappe.get_all("Sales Order", filters={"customer": customer}, pluck="name"),
		"Dunning": frappe.get_all("Dunning", filters={"customer": customer}, pluck="name"),
	}
	logs = []
	for doctype, names in references.items():
		if names:
			logs += frappe.get_all(
				PAYMENT_LOG,
				filters={"linked_doctype": doctype, "linked_docname": ["in", names]},
				fields=[
					"name",
					"linked_doctype",
					"linked_docname",
					"company",
					"status",
					"modified",
					"amount_paid",
					"payment_entry",
					"payment_reference",
				],
				order_by="creation asc",
			)
	return logs


def is_money_in_log(log) -> bool:
	return bool(log.status not in UNPAID_LOG_STATUSES or flt(log.amount_paid) or log.payment_entry)


def has_money_on_its_way(customer: str) -> bool:
	logs = get_payment_logs(customer)
	recent = add_to_date(now_datetime(), minutes=-LINK_IN_USE_MINUTES)
	if any(is_money_in_log(log) or get_datetime(log.modified) > recent for log in logs):
		return True
	if any(has_unbooked_charge(log.linked_doctype, log.linked_docname) for log in logs):
		return True
	try:
		if any(is_at_paystack(log) for log in logs):
			return True
		invoices = get_own_invoices(customer)
		return not all(is_unpaid(frappe.get_doc("Sales Invoice", name)) for name in invoices)
	except Exception:
		# Paystack could not be asked. Uncertain means do not cancel
		frappe.log_error(title="Unpaid sign-up: Paystack not asked", message=frappe.get_traceback())
		return True


def is_at_paystack(log) -> bool:
	"""Paid, or still being processed, on the log's last attempt."""
	transaction = last_transaction(log)
	return bool(transaction) and transaction.get("status") not in RETRYABLE_STATUSES
