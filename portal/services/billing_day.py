import calendar

import frappe
from frappe.utils import add_months, getdate

BILLING_DAY_FIELD = "custom_billing_day"
LAST_BILLING_DAY = 28


def next_billing_date(posting_date, day: int):
	"""The first date on or after posting_date that falls on the billing day."""
	posting_date = getdate(posting_date)
	if posting_date.day <= day:
		return posting_date.replace(day=day)
	next_month = add_months(posting_date.replace(day=1), 1)
	return next_month.replace(day=min(day, calendar.monthrange(next_month.year, next_month.month)[1]))


def get_billing_day(customer: str) -> int | None:
	return int(frappe.db.get_value("Customer", customer, BILLING_DAY_FIELD) or 0) or None


def apply_billing_day(invoice, method=None) -> None:
	"""Due date of a new subscription invoice is the customer's billing day. Saved invoices keep theirs."""
	if not invoice.is_new() or not invoice.get("subscription"):
		return
	day = get_billing_day(invoice.customer)
	if not day:
		return
	due_date = next_billing_date(invoice.posting_date, day)
	invoice.due_date = due_date
	invoice.set("payment_schedule", [])
	invoice.append("payment_schedule", {"due_date": due_date, "invoice_portion": 100})
