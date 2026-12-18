"""Pause a plan for one to three months (spec 061 Decisions 27 and 31).

The pause starts when the month already paid for ends. While it lasts the visit generator makes no visits, and each
month's invoice holds only the pause fee, which the card on file pays on the normal billing day (see
`overrides/subscription.py`)."""

import frappe
from frappe import _
from frappe.utils import add_days, add_months, cint, flt, getdate

from portal.services import closures, customer_notifications, message_blocks, plan_access, properties
from portal.services.plan_access import get_date_text
from portal.services.serializers import get_visit_date_text

PAUSE_FEE_ITEM = "SVC-PAUSE-FEE"
REASON = _("Plan paused at your request.")
HISTORY_SUBJECT = "Plan paused"
CANCELLED_SUBJECT = "Pause cancelled"
PLAN_LINK = "/portal/account/plan"


class PauseNotAllowed(frappe.ValidationError):
	pass


def is_paused_on(subscription, day) -> bool:
	start, end = subscription.get("custom_paused_from"), subscription.get("custom_paused_until")
	return bool(start and end and getdate(start) <= getdate(day) < getdate(end))


def has_pause_ahead(subscription) -> bool:
	"""A pause that has not ended: running now or booked for the next month."""
	end = subscription.get("custom_paused_until")
	return bool(end and getdate(end) > getdate())


def get_fee_line(subscription) -> dict | None:
	"""The only line of an invoice for a paused month."""
	if not is_paused_on(subscription, subscription.current_invoice_start):
		return None
	fee = flt(plan_access.get_setting("pause_fee_per_month"))
	return {"item_code": PAUSE_FEE_ITEM, "qty": 1, "rate": fee, "description": _("Pause fee for the month")}


def get_pauses_in_last_year(subscription) -> int:
	"""Pauses made, less the ones cancelled before they started: those never took a month off."""
	filters = {
		"reference_doctype": "Subscription",
		"reference_name": subscription.name,
		"comment_type": "Info",
		"creation": [">", add_months(getdate(), -12)],
	}
	return frappe.db.count("Comment", {**filters, "subject": HISTORY_SUBJECT}) - frappe.db.count(
		"Comment", {**filters, "subject": CANCELLED_SUBJECT}
	)


def get_month_starts(start, end) -> list:
	day, months = getdate(start).replace(day=1), []
	while day < getdate(end):
		months.append(day)
		day = add_months(day, 1)
	return months


def get_paused_share_after(start, end) -> float:
	"""The highest share of running plans that would be paused in any month of the window, this pause included."""
	running = frappe.db.count("Subscription", {"status": ["in", properties.RUNNING_STATUSES]}) or 1
	worst = 0
	for month in get_month_starts(start, end):
		month_end = add_months(month, 1)
		paused = frappe.db.count(
			"Subscription",
			{
				"status": ["in", properties.RUNNING_STATUSES],
				"custom_paused_from": ["<", month_end],
				"custom_paused_until": [">", month],
			},
		)
		worst = max(worst, (paused + 1) * 100 / running)
	return worst


def get_window(subscription, months: int) -> tuple:
	start = plan_access.get_next_period_start(subscription)
	return start, add_months(start, months)


def get_problem(subscription, months: int) -> str | None:
	"""Why this pause is not allowed, in words for the customer, or None."""
	least, most = (
		cint(plan_access.get_setting("pause_minimum_months")),
		cint(plan_access.get_setting("pause_maximum_months")),
	)
	if not least <= months <= most:
		return _("You can pause for {0} to {1} months.").format(least, most)
	if has_pause_ahead(subscription):
		return _("This plan is already paused.")
	if subscription.cancel_at_period_end:
		return _("This plan is ending, so it cannot be paused.")
	if get_pauses_in_last_year(subscription) >= cint(plan_access.get_setting("pause_maximum_per_year")):
		return _("You have already paused this plan in the last 12 months.")
	start, end = get_window(subscription, months)
	if closures.overlaps_closure(start, add_days(end, -1)):
		return _("That pause falls in our winter rest, when we do not visit anyway. Pick other months.")
	if get_paused_share_after(start, end) > flt(plan_access.get_setting("pause_maximum_share_percent")):
		return _("We have no room for another pause in those months. Please try other months or call us.")
	return None


def get_options(subscription_name: str, customer: str) -> dict:
	"""What the pause screen shows: the months to pick and, for each, the dates and the fee."""
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	least, most = (
		cint(plan_access.get_setting("pause_minimum_months")),
		cint(plan_access.get_setting("pause_maximum_months")),
	)
	return {
		"subscription": subscription.name,
		"property": plan_access.get_property_text(subscription),
		"choices": [get_choice(subscription, months) for months in range(max(least, 1), most + 1)],
	}


def get_choice(subscription, months: int) -> dict:
	start, end = get_window(subscription, months)
	fee = flt(plan_access.get_setting("pause_fee_per_month"))
	return {
		"months": months,
		"startsOn": str(start),
		"startsOnText": get_date_text(start),
		"resumesOn": str(end),
		"resumesOnText": get_date_text(end),
		"fee": fee * months,
		"feePerMonth": fee,
		"problem": get_problem(subscription, months),
	}


def pause(subscription_name: str, customer: str, months: int) -> dict:
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	months = cint(months)
	problem = get_problem(subscription, months)
	if problem:
		frappe.throw(problem, PauseNotAllowed)
	start, end = get_window(subscription, months)
	subscription.update(
		{
			"custom_paused_from": start,
			"custom_paused_until": end,
			"custom_pause_confirmed_on": None,
			"custom_pause_reminded_on": None,
		}
	)
	subscription.save(ignore_permissions=True)
	add_history(subscription, HISTORY_SUBJECT, _("Paused from {0} until {1}.").format(start, end))
	skip_visits_in_pause(subscription)
	send_paused(subscription)
	return get_state(subscription)


def skip_visits_in_pause(subscription) -> None:
	"""Visits already made inside the pause are marked Skipped, never deleted (spec 056)."""
	names = frappe.get_all(
		"Service Visit",
		filters={
			"subscription": subscription.name,
			"status": "Upcoming",
			"scheduled_date": [
				"between",
				[subscription.custom_paused_from, add_days(subscription.custom_paused_until, -1)],
			],
		},
		pluck="name",
		order_by="scheduled_date asc",
	)
	for name in names:
		closures.skip_visit(name, REASON)


def has_started(subscription) -> bool:
	return bool(
		subscription.get("custom_paused_from") and getdate(subscription.custom_paused_from) <= getdate()
	)


def get_early_resume_date(subscription):
	"""The first day not yet billed, when that is before the pause ends: a started pause can end there, since the months
	before it are already billed their pause fee. None when the pause is not running or ends no later."""
	if not (has_pause_ahead(subscription) and has_started(subscription)):
		return None
	day = plan_access.get_next_period_start(subscription)
	return day if day < getdate(subscription.custom_paused_until) else None


def get_state(subscription) -> dict | None:
	"""The pause the plan page shows, or None."""
	if not has_pause_ahead(subscription):
		return None
	early = get_early_resume_date(subscription)
	return {
		"canCancel": not has_started(subscription),
		"earlyResumeOnText": get_date_text(early) if early else None,
		"startsOn": str(subscription.custom_paused_from),
		"startsOnText": get_date_text(subscription.custom_paused_from),
		"resumesOn": str(subscription.custom_paused_until),
		"resumesOnText": get_date_text(subscription.custom_paused_until),
		"isConfirmed": bool(subscription.custom_pause_confirmed_on),
		"needsConfirmation": is_reminder_due(subscription) or bool(subscription.custom_pause_reminded_on),
	}


def send_paused(subscription) -> None:
	months = round(
		(getdate(subscription.custom_paused_until) - getdate(subscription.custom_paused_from)).days / 30
	)
	fee = flt(plan_access.get_setting("pause_fee_per_month"))
	last_visit = plan_access.get_paid_until(subscription)
	customer_notifications.notify(
		subscription.party,
		"Plan Paused",
		_("Plan paused"),
		_(
			"Your plan at {0} is paused from {1} until {2}. You pay {3} a month while it is paused, on your usual billing day. Visits start again on {2}."
		).format(
			plan_access.get_property_text(subscription),
			get_date_text(subscription.custom_paused_from),
			get_date_text(subscription.custom_paused_until),
			plan_access.get_money_text(fee),
		),
		PLAN_LINK,
		("Subscription", subscription.name),
		is_once=False,
		whatsapp_values={
			"resume_date": get_date_text(subscription.custom_paused_until),
			"last_date": get_date_text(last_visit),
			"months": months,
		},
	)


def get_pause_visits(subscription, start) -> list[str]:
	"""Visits the pause marked Skipped from the date on, which a shorter pause gives back."""
	return frappe.get_all(
		"Service Visit",
		filters={
			"subscription": subscription.name,
			"status": "Skipped",
			"reason": REASON,
			"scheduled_date": [">=", getdate(start)],
		},
		pluck="name",
		order_by="scheduled_date asc",
	)


def add_history(subscription, subject: str, content: str) -> None:
	frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": "Subscription",
			"reference_name": subscription.name,
			"subject": subject,
			"content": content,
		}
	).insert(ignore_permissions=True)


def cancel_pause(subscription_name: str, customer: str) -> dict | None:
	"""Takes back a pause that has not started. It does not count as the year's pause."""
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	if not has_pause_ahead(subscription) or has_started(subscription):
		frappe.throw(_("There is no pause waiting to start on this plan."), PauseNotAllowed)
	first_day = subscription.custom_paused_from
	end_all(subscription, first_day, _("Pause cancelled. Visits carry on as before."))
	add_history(
		subscription, CANCELLED_SUBJECT, _("Pause from {0} cancelled before it started.").format(first_day)
	)
	return get_state(subscription)


def resume_early(subscription_name: str, customer: str) -> dict | None:
	"""Ends a running pause at the first day not yet billed, so the customer pays no pause fee for the months after it."""
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	day = get_early_resume_date(subscription)
	if not day:
		frappe.throw(_("This pause cannot end earlier than it will."), PauseNotAllowed)
	end_all(subscription, day, _("Plan restarted early."), until=day)
	return get_state(subscription)


def end_all(subscription, from_day, history: str, until=None) -> None:
	"""Clears the pause (or shortens it to end `until`), gives back the visits the pause skipped from `from_day` on and
	tells the customer."""
	replaced = get_pause_visits(subscription, from_day)
	if until:
		subscription.custom_paused_until = until
	else:
		subscription.update({"custom_paused_from": None, "custom_paused_until": None})
	subscription.update({"custom_pause_confirmed_on": None, "custom_pause_reminded_on": None})
	subscription.save(ignore_permissions=True)
	if until:
		add_history(subscription, "Plan restarted early", history)
	from portal.services import visit_schedule

	visit_schedule.create_visits_for_subscription(
		subscription.name, is_announced=False, replacing=tuple(replaced)
	)
	send_resumed(subscription, from_day, history)


def send_resumed(subscription, day, text: str) -> None:
	date_text = plan_access.get_date_text(day)
	customer_notifications.notify(
		subscription.party,
		"Plan Resumed",
		_("Your plan is running again"),
		_("{0} Your visits at {1} are back from {2}.").format(
			text, plan_access.get_property_text(subscription), date_text
		),
		PLAN_LINK,
		("Subscription", subscription.name),
		is_once=False,
		whatsapp_values={"resume_date": date_text, "link": message_blocks.get_portal_link(PLAN_LINK)},
	)


def is_reminder_due(subscription) -> bool:
	days = cint(plan_access.get_setting("pause_reminder_days"))
	end = subscription.get("custom_paused_until")
	return bool(end and getdate() >= add_days(getdate(end), -days) and getdate() < getdate(end))


def confirm_resume(subscription_name: str, customer: str) -> dict | None:
	"""The customer says the resume date is right. Without it the plan still resumes on that date."""
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	if not has_pause_ahead(subscription):
		frappe.throw(_("This plan is not paused."), PauseNotAllowed)
	subscription.custom_pause_confirmed_on = getdate()
	subscription.save(ignore_permissions=True)
	return get_state(subscription)


def send_resume_reminders() -> None:
	"""Daily job: one reminder for each pause, when the resume date is the setting's days away."""
	for name in frappe.get_all(
		"Subscription",
		filters={"custom_paused_until": [">", getdate()], "custom_pause_reminded_on": ["is", "not set"]},
		pluck="name",
	):
		subscription = frappe.get_doc("Subscription", name)
		if is_reminder_due(subscription) and subscription.party_type == "Customer":
			send_resume_reminder(subscription)
			frappe.db.set_value(
				"Subscription", name, "custom_pause_reminded_on", getdate(), update_modified=False
			)


def send_resume_reminder(subscription) -> None:
	resume = get_visit_date_text(getdate(subscription.custom_paused_until))
	customer_notifications.notify(
		subscription.party,
		"Plan Resume Reminder",
		_("Your plan restarts soon"),
		_(
			"Your plan at {0} restarts on {1}. Please confirm the date, or tell us if you need to change it."
		).format(plan_access.get_property_text(subscription), resume),
		PLAN_LINK,
		("Subscription", subscription.name),
		is_once=False,
		whatsapp_values={"resume_date": resume, "link": message_blocks.get_portal_link(PLAN_LINK)},
	)
