"""The visit guarantee (spec 061 Decision 30): a paid week with no completed visit is credited off the next invoice.

The credit is part of the discount on the subscription's next invoice, not a credit note and not a negative line:
ERPNext refuses a negative rate unless that is allowed for every item. The customer pays one invoice, its remarks say
what the credit is for, and no second document has to be matched to it. The Service Visit carries the
credit (`credit_amount`) until an invoice uses it (`credit_invoice`), so the job can run twice and an invoice never
takes one twice.

Rule: the monthly price divided by the visits the plan has in that month, rounded as `visit_credit_rounding` says."""

import math

import frappe
from frappe import _
from frappe.utils import add_days, add_months, flt, get_first_day, get_last_day, getdate

from portal.services import (
	billing_day,
	closures,
	customer_notifications,
	message_blocks,
	plan_access,
	plan_pause,
)
from portal.services.properties import RUNNING_STATUSES
from portal.services.visit_changes import SKIPPED as SKIPPED_BY_CUSTOMER

CREDIT_ITEM = "SVC-VISIT-CREDIT"
VISIT = "Service Visit"
REASON = _("We could not visit in this week. The visit is credited off your next invoice.")
NEAREST = "Nearest rand"


def get_week_start(day):
	day = getdate(day)
	return add_days(day, -day.weekday())


def round_credit(amount: float) -> float:
	if plan_access.get_setting("visit_credit_rounding") == NEAREST:
		return float(math.floor(amount + 0.5))
	return float(math.floor(amount))


def get_visits_in_month(subscription: str, day) -> int:
	return (
		frappe.db.count(
			VISIT,
			{
				"subscription": subscription,
				"status": ["!=", "Rescheduled"],
				"scheduled_date": ["between", [get_first_day(day), get_last_day(day)]],
			},
		)
		or 1
	)


def get_credit_amount(subscription, day) -> float:
	"""The monthly price divided by that month's visits, rounded."""
	return round_credit(
		flt(plan_access.get_monthly_price(subscription)) / get_visits_in_month(subscription.name, day)
	)


def has_completed_visit_in_week(subscription: str, day) -> bool:
	start = get_week_start(day)
	return bool(
		frappe.db.exists(
			VISIT,
			{
				"subscription": subscription,
				"status": "Completed",
				"scheduled_date": ["between", [start, add_days(start, 6)]],
			},
		)
	)


def get_missed_visits(subscription) -> list:
	"""The first missed visit of each week that ended, within the look-back days, not yet credited."""
	oldest = add_days(getdate(), -(plan_access.get_setting("visit_credit_look_back_days") or 35))
	rows = frappe.get_all(
		VISIT,
		filters={
			"subscription": subscription.name,
			"status": ["in", ["Upcoming", "Skipped"]],
			"scheduled_date": ["between", [oldest, add_days(get_week_start(getdate()), -1)]],
		},
		fields=["name", "scheduled_date", "customer_request", "status", "credit_amount"],
		order_by="scheduled_date asc",
	)
	missed, weeks = [], set()
	for row in rows:
		week = get_week_start(row.scheduled_date)
		if flt(row.credit_amount) or week in weeks or not is_ours_to_credit(subscription, row):
			continue
		weeks.add(week)
		missed.append(row)
	return missed


def is_ours_to_credit(subscription, row) -> bool:
	"""Not a visit the customer skipped, nor one in the winter rest or a pause, nor a week that has a completed visit."""
	if row.customer_request == SKIPPED_BY_CUSTOMER:
		return False
	if closures.is_closed(row.scheduled_date) or plan_pause.is_paused_on(subscription, row.scheduled_date):
		return False
	return not has_completed_visit_in_week(subscription.name, row.scheduled_date)


def raise_credits() -> None:
	"""Daily job. One subscription's failure is logged and the others go on."""
	for name in frappe.get_all(
		"Subscription",
		filters={
			"custom_create_service_visits": 1,
			"status": ["in", RUNNING_STATUSES],
			"party_type": "Customer",
		},
		pluck="name",
	):
		frappe.db.savepoint("visit_credit")
		try:
			raise_credits_for_subscription(frappe.get_doc("Subscription", name))
		except Exception:
			frappe.db.rollback(save_point="visit_credit")
			frappe.log_error(title=f"Visit credit not made for {name}")


def raise_credits_for_subscription(subscription) -> list[str]:
	"""A customer with an overdue invoice has not paid for the week, so gets no credit until they have."""
	if billing_day.has_overdue_invoice(subscription.party):
		return []
	done = []
	for row in get_missed_visits(subscription):
		amount = get_credit_amount(subscription, row.scheduled_date)
		if amount <= 0:
			continue
		visit = frappe.get_doc(VISIT, row.name)
		visit.update({"status": "Skipped", "reason": visit.reason or REASON, "credit_amount": amount})
		visit.save(ignore_permissions=True)
		send_credit_message(subscription, visit, amount)
		done.append(visit.name)
	return done


def send_credit_message(subscription, visit, amount: float) -> None:
	date_text = plan_access.get_date_text(visit.scheduled_date)
	customer_notifications.notify(
		subscription.party,
		"Visit Credit",
		_("Visit credited"),
		_("We could not visit on {0}. {1} comes off your next invoice.").format(
			date_text, plan_access.get_money_text(amount)
		),
		f"/portal/schedule/{visit.name}",
		(VISIT, visit.name),
		whatsapp_values={
			"old_date": date_text,
			"amount": plan_access.get_money_text(amount),
			"link": message_blocks.get_portal_link(f"/portal/schedule/{visit.name}"),
		},
	)


def get_pending_credits(subscription: str) -> list:
	return frappe.get_all(
		VISIT,
		filters={
			"subscription": subscription,
			"credit_amount": [">", 0],
			"credit_invoice": ["is", "not set"],
		},
		fields=["name", "scheduled_date", "credit_amount"],
		order_by="scheduled_date asc",
	)


def apply_to_invoice(invoice, method=None) -> None:
	"""Sales Invoice before_validate: the pending credits of the subscription come off a new subscription invoice as part
	of its discount, never more than the invoice's total. What does not fit waits for the next invoice. The visits are
	marked once the invoice exists (`mark_used`)."""
	if (
		not invoice.get("subscription")
		or invoice.is_return
		or invoice.get("amended_from")
		or not invoice.is_new()
	):
		return
	room = sum(flt(row.rate) * flt(row.qty) for row in invoice.items) - flt(invoice.discount_amount)
	used, total = [], 0.0
	for credit in get_pending_credits(invoice.subscription):
		if flt(credit.credit_amount) > room - total:
			break
		used.append(credit.name)
		total += flt(credit.credit_amount)
	if not used:
		return
	invoice.apply_discount_on = invoice.get("apply_discount_on") or "Grand Total"
	invoice.discount_amount = flt(flt(invoice.discount_amount) + total, 2)
	invoice.remarks = " ".join(
		part
		for part in (
			invoice.get("remarks"),
			_("Includes a credit of {0} for a visit we missed.").format(plan_access.get_money_text(total)),
		)
		if part
	)
	invoice.flags.credited_visits = used


def mark_used(invoice, method=None) -> None:
	"""Sales Invoice after_insert."""
	for name in invoice.flags.credited_visits or []:
		frappe.db.set_value(VISIT, name, "credit_invoice", invoice.name, update_modified=False)
