import calendar

import frappe
from frappe import _
from frappe.utils import add_days, add_months, flt, format_date, getdate, nowdate

from portal.services import payments

BILLING_DAY_FIELD = "custom_billing_day"
# The customer's days are 1 to 28. END_OF_MONTH stands for the last day of any month, so the Select
# field needs no 29 or 30 and February needs no special case (owner, 2026-11-30)
LAST_BILLING_DAY = 28
END_OF_MONTH = 31
CHANGED_ON_FIELD = "custom_billing_day_changed_on"


def get_due_date_in_month(any_date, day: int):
	"""The billing day in the month of any_date. The end of month day, or a day the month lacks, is its last day."""
	last_day = calendar.monthrange(any_date.year, any_date.month)[1]
	return any_date.replace(day=min(day, last_day))


def next_billing_date(posting_date, day: int):
	"""The first date on or after posting_date that falls on the billing day."""
	posting_date = getdate(posting_date)
	due_date = get_due_date_in_month(posting_date, day)
	if posting_date <= due_date:
		return due_date
	return get_due_date_in_month(add_months(posting_date.replace(day=1), 1), day)


def get_billing_day(customer: str) -> int | None:
	return int(frappe.db.get_value("Customer", customer, BILLING_DAY_FIELD) or 0) or None


def apply_billing_day(invoice, method=None) -> None:
	"""Due date of a new subscription invoice is the customer's billing day. Saved invoices keep theirs."""
	if not invoice.is_new() or invoice.get("amended_from") or not invoice.get("subscription"):
		return
	day = get_billing_day(invoice.customer)
	if not day:
		return
	due_date = next_billing_date(invoice.posting_date, day)
	invoice.due_date = due_date
	# ERPNext 15 refuses a due date past the customer's terms ("Due on Receipt" means the posting date).
	# The template is filled in again after this hook, so the check is switched off instead
	invoice.ignore_default_payment_terms_template = 1
	invoice.set("payment_schedule", [])
	invoice.append("payment_schedule", {"due_date": due_date, "invoice_portion": 100})


def has_overdue_invoice(customer: str) -> bool:
	return bool(
		frappe.db.exists(
			"Sales Invoice",
			{
				"customer": customer,
				"docstatus": 1,
				"is_return": 0,
				"outstanding_amount": [">", 0],
				"due_date": ["<", nowdate()],
			},
		)
	)


def get_next_change_date(customer: str):
	"""The first day the customer may change the day again, or None when they may now."""
	changed_on = frappe.db.get_value("Customer", customer, CHANGED_ON_FIELD)
	interval = flt(frappe.get_single(payments.SETTINGS).billing_day_change_interval_days)
	# 0 means no limit (owner, 2026-11-30)
	if not changed_on or interval <= 0:
		return None
	allowed_on = add_days(changed_on, int(interval))
	return allowed_on if getdate(allowed_on) > getdate(nowdate()) else None


def get_block_reason(customer: str) -> str | None:
	"""The plain-English reason the customer cannot change the day now, or None."""
	if not payments.get_payment_method(customer):
		return _("Save a card first. Your card is charged on your billing date.")
	if has_overdue_invoice(customer):
		return _("Pay your overdue invoice first, then change your billing date.")
	allowed_on = get_next_change_date(customer)
	if allowed_on:
		return _("You changed your billing date recently. You can change it again on {0}.").format(
			format_date(allowed_on, "d MMMM yyyy")
		)
	return None


def get_billing_day_state(customer: str) -> dict:
	reason = get_block_reason(customer)
	allowed_on = get_next_change_date(customer)
	return {
		"day": get_billing_day(customer),
		"canChange": reason is None,
		"reason": reason,
		"nextChangeOn": str(getdate(allowed_on)) if allowed_on else None,
	}


def update_billing_day(customer: str, day) -> dict:
	"""The customer picks their billing date. Every limit is checked again here."""
	try:
		day = int(day)
	except (TypeError, ValueError):
		frappe.throw(_("Choose a day from 1 to {0}.").format(END_OF_MONTH))
	if not 1 <= day <= END_OF_MONTH:
		frappe.throw(_("Choose a day from 1 to {0}.").format(END_OF_MONTH))
	# The 29th, 30th and 31st all mean the end of the month
	if day > LAST_BILLING_DAY:
		day = END_OF_MONTH
	reason = get_block_reason(customer)
	if reason:
		frappe.throw(reason)
	frappe.db.set_value("Customer", customer, {BILLING_DAY_FIELD: str(day), CHANGED_ON_FIELD: nowdate()})
	from portal.services.notification_events import send_billing_day_changed

	send_billing_day_changed(customer, day, END_OF_MONTH)
	return get_billing_day_state(customer)
