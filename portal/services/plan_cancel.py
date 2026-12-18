"""Cancel a plan (spec 061 Decisions 17 and 27): visits continue to the end of the month already paid, there is no
refund, and ERPNext ends the Subscription at the end of that period."""

import frappe
from frappe import _
from frappe.utils import cint, getdate

from portal.services import customer_notifications, message_blocks, plan_access, plan_pause, visit_changes

PLAN_LINK = "/portal/account/plan"


class CancelNotAllowed(frappe.ValidationError):
	pass


def get_reasons() -> list[str]:
	text = plan_access.get_setting("cancellation_reasons") or ""
	return [line.strip() for line in text.splitlines() if line.strip()]


def get_last_bill_date(subscription):
	"""The date of the latest invoice. After the paid month ends there is no other."""
	posting = frappe.db.get_value(
		subscription.invoice_document_type,
		{"subscription": subscription.name, "docstatus": 1},
		"posting_date",
		order_by="posting_date desc",
	)
	return getdate(posting) if posting else None


def get_info(subscription_name: str, customer: str) -> dict:
	"""What the cancel screen shows before it asks anything: the pause alternative, the dates and the reasons."""
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	if subscription.cancel_at_period_end:
		return {**get_dates(subscription), "isEnding": True, "canPause": False, "reasons": []}
	least = max(cint(plan_access.get_setting("pause_minimum_months")), 1)
	return {
		**get_dates(subscription),
		"isEnding": False,
		"canPause": plan_pause.get_problem(subscription, least) is None,
		"reasons": get_reasons(),
	}


def get_dates(subscription) -> dict:
	paid_until = plan_access.get_paid_until(subscription)
	last_bill = get_last_bill_date(subscription)
	return {
		"subscription": subscription.name,
		"property": plan_access.get_property_text(subscription),
		"lastVisitsOn": str(paid_until),
		"lastVisitsOnText": plan_access.get_date_text(paid_until),
		"lastBillOn": str(last_bill) if last_bill else None,
		"lastBillOnText": plan_access.get_date_text(last_bill) if last_bill else None,
	}


def cancel(subscription_name: str, customer: str, reason: str) -> dict:
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	if subscription.cancel_at_period_end:
		frappe.throw(_("This plan is already ending."), CancelNotAllowed)
	if reason not in get_reasons():
		frappe.throw(_("Pick one of the reasons."), CancelNotAllowed)
	subscription.cancel_at_period_end = 1
	# A change that had not started never starts
	subscription.update({"custom_pending_change": None, "custom_pending_change_from": None})
	subscription.save(ignore_permissions=True)
	subscription.add_comment("Comment", _("The customer cancelled the plan. Reason: {0}").format(reason))
	skip_visits_after_paid_month(subscription)
	send_cancelled(subscription)
	return get_dates(subscription) | {"isEnding": True, "canPause": False, "reasons": []}


def skip_visits_after_paid_month(subscription) -> None:
	"""Visits already made beyond the paid month are marked Skipped, never deleted (spec 056)."""
	for name in frappe.get_all(
		"Service Visit",
		filters={
			"subscription": subscription.name,
			"status": "Upcoming",
			"scheduled_date": [">", plan_access.get_paid_until(subscription)],
		},
		pluck="name",
		order_by="scheduled_date asc",
	):
		visit_changes.mark_skipped(name, _("Your plan ends after the month you have paid for."))


def send_cancelled(subscription) -> None:
	paid_until = plan_access.get_date_text(plan_access.get_paid_until(subscription))
	customer_notifications.notify(
		subscription.party,
		"Plan Cancelled",
		_("Plan cancelled"),
		_(
			"Your plan at {0} is cancelled. We keep visiting until {1}, and you pay nothing more after your last bill."
		).format(plan_access.get_property_text(subscription), paid_until),
		PLAN_LINK,
		("Subscription", subscription.name),
		is_once=False,
		whatsapp_values={"last_date": paid_until, "link": message_blocks.get_portal_link(PLAN_LINK)},
	)
