"""A customer skips a visit or asks to move it; staff accept or decline the move in Desk (spec 042).

The portal API checks that the visit is the session customer's before it calls `skip` or `request_reschedule`, so
those two save with `ignore_permissions` (a customer can only read a visit). Staff answers check write permission."""

import re
from datetime import datetime, timedelta

import frappe
from frappe import _
from frappe.utils import add_days, cint, escape_html, getdate, now_datetime, to_timedelta

from portal.services import customer_notifications, public_holidays, visit_change_alerts, visit_change_raven
from portal.services.serializers import get_visit_date_text

SETTINGS = "Evergro Portal Settings"
VISIT = "Service Visit"
SKIPPED = "Skipped by customer"
REQUESTED = "Reschedule requested"
ACCEPTED = "Reschedule accepted"
DECLINED = "Reschedule declined"
MAX_NOTE_LENGTH = 500
# What a moved visit carries over; the outcome (arrival, photos, summary) stays with the original
COPIED_FIELDS = (
	"customer",
	"address",
	"subscription",
	"service",
	"window_start",
	"window_end",
	"notes",
	"team_note",
	"visit_revenue",
	"target_rate",
	"budgeted_hours",
)
# What staff pick when they move a visit; the customer reads it in the Visit Moved message
RESCHEDULE_REASONS = ("Rain", "Breakdown", "Public holiday", "Staff off", "Other")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def get_start(visit) -> datetime:
	"""The visit starts at its window's start, or at midnight when it has no window (Decision 3)."""
	midnight = datetime.combine(getdate(visit.scheduled_date), datetime.min.time())
	return midnight + to_timedelta(visit.window_start or "00:00:00")


def is_before_cut_off(visit, setting: str) -> bool:
	# Nothing is skipped or moved once the crew has arrived (spec 072)
	if visit.status != "Upcoming" or visit.arrival_time:
		return False
	hours = cint(frappe.db.get_single_value(SETTINGS, setting))
	return now_datetime() < get_start(visit) - timedelta(hours=hours)


def can_skip(visit) -> bool:
	return is_before_cut_off(visit, "skip_cut_off_hours")


def get_reschedule_dates(visit) -> list:
	"""Weekdays from tomorrow to the end of the window, without days the customer already has a visit (Decision 5) and
	without public holidays (spec 048)."""
	if visit.customer_request == REQUESTED or not is_before_cut_off(visit, "reschedule_cut_off_hours"):
		return []
	today = getdate()
	last = add_days(today, cint(frappe.db.get_single_value(SETTINGS, "reschedule_window_days")))
	taken = {
		getdate(day)
		for day in frappe.get_all(
			VISIT,
			filters={
				"customer": visit.customer,
				"status": "Upcoming",
				"scheduled_date": ["between", [today, last]],
			},
			pluck="scheduled_date",
		)
	}
	taken.add(getdate(visit.scheduled_date))
	taken |= public_holidays.get_holidays(today, last)
	days = (add_days(today, offset) for offset in range(1, (last - today).days + 1))
	return [day for day in days if day.weekday() < 5 and day not in taken]


def get_change_fields(visit) -> dict:
	"""What the portal needs to offer Skip and Ask to move, and to show a request."""
	dates = get_reschedule_dates(visit)
	return {
		"canSkip": can_skip(visit),
		"canReschedule": bool(dates),
		"rescheduleDates": [{"isoDate": day.isoformat(), "label": get_visit_date_text(day)} for day in dates],
		"request": get_request(visit),
	}


def get_request(visit) -> dict | None:
	if not visit.customer_request:
		return None
	return {
		"state": visit.customer_request,
		"requestedDate": get_visit_date_text(getdate(visit.requested_date)) if visit.requested_date else None,
		"note": visit.request_note or None,
		"declineReason": visit.decline_reason or None,
	}


def skip(name: str):
	visit = frappe.get_doc(VISIT, name)
	if not can_skip(visit):
		frappe.throw(_("This visit can no longer be skipped."), frappe.ValidationError)
	had_request = visit.customer_request == REQUESTED
	visit.update(
		{
			"status": "Skipped",
			"reason": _(
				"You chose to skip this visit. The crew will not come and your price does not change."
			),
			"customer_request": SKIPPED,
			"requested_date": None,
			"request_note": None,
			"decline_reason": None,
		}
	)
	visit.save(ignore_permissions=True)
	# A move that was waiting is answered by the skip
	visit_change_alerts.close_todos(visit.name)
	# In the request's Raven thread, so whoever read the request sees it is closed (spec 045 Decision 12)
	visit_change_alerts.alert_staff(visit, describe_skip(visit), is_reply=had_request)
	send_confirmation("send_visit_skipped", visit)
	return visit


def request_reschedule(name: str, date: str, note: str | None = None):
	visit = frappe.get_doc(VISIT, name)
	if visit.customer_request == REQUESTED:
		frappe.throw(_("We already have your request to move this visit."), frappe.ValidationError)
	day = parse_date(date)
	if day not in get_reschedule_dates(visit):
		frappe.throw(_("Pick one of the dates offered."), frappe.ValidationError)
	note = (note or "").strip()
	if len(note) > MAX_NOTE_LENGTH:
		frappe.throw(_("Keep the note under {0} characters.").format(MAX_NOTE_LENGTH), frappe.ValidationError)
	visit.update(
		{
			"customer_request": REQUESTED,
			"requested_date": day,
			"request_note": note or None,
			"decline_reason": None,
		}
	)
	visit.save(ignore_permissions=True)
	visit_change_alerts.alert_staff(visit, describe_request(visit))
	send_confirmation("send_visit_change_requested", visit)
	return visit


def send_confirmation(event: str, visit) -> None:
	"""The customer's own row and push for what they just did (spec 049). Imported here: the events read Home, which
	reads this module."""
	from portal.services import notification_events

	getattr(notification_events, event)(visit)


def parse_date(value) -> datetime.date:
	if not ISO_DATE.match(str(value or "")):
		frappe.throw(_("Pick one of the dates offered."), frappe.ValidationError)
	return getdate(value)


def accept(name: str) -> str:
	"""Makes the new visit on the asked date and marks the original Rescheduled. Returns the new visit."""
	visit = get_pending(name)
	if getdate(visit.requested_date) <= getdate():
		frappe.throw(_("The requested date has passed. Decline the request instead."), frappe.ValidationError)
	new_visit = move_visit(
		visit,
		visit.requested_date,
		_("Moved to {0} at your request.").format(get_visit_date_text(getdate(visit.requested_date))),
		customer_request=ACCEPTED,
	)
	visit_change_alerts.close_todos(visit.name)
	notify_reschedule_answered(visit)
	return new_visit.name


def move_visit(visit, new_date, reason: str, **original_values):
	"""A visit never changes its date: the original is marked Rescheduled and a new visit on the date carries the same
	information (spec 056). Returns the new visit."""
	if visit.status != "Upcoming":
		frappe.throw(_("Only an upcoming visit can be moved."), frappe.ValidationError)
	if getdate(new_date) == getdate(visit.scheduled_date):
		frappe.throw(_("Pick another day than the visit's own."), frappe.ValidationError)
	new_visit = frappe.get_doc(
		{
			"doctype": VISIT,
			"scheduled_date": new_date,
			"status": "Upcoming",
			**{field: visit.get(field) for field in COPIED_FIELDS},
			"crew": [{"employee": member.employee} for member in visit.crew],
			"tasks": [{"task": row.task} for row in visit.tasks],
		}
	)
	new_visit.flags.keeps_budget = True
	new_visit.insert(ignore_permissions=True)
	visit.update(
		{"status": "Rescheduled", "rescheduled_to": new_visit.name, "reason": reason, **original_values}
	)
	visit.save(ignore_permissions=True)
	return new_visit


def mark_skipped(name: str, reason: str) -> None:
	"""A plan change, pause or end skips a visit through the document, so a waiting request to move it closes the usual way."""
	visit = frappe.get_doc(VISIT, name)
	visit.update({"status": "Skipped", "reason": reason})
	visit.save(ignore_permissions=True)


def mark_upcoming(name: str) -> None:
	"""A pause taken back or ended early gives the visit it skipped back to the schedule."""
	visit = frappe.get_doc(VISIT, name)
	visit.update({"status": "Upcoming", "reason": None})
	visit.save(ignore_permissions=True)


def reschedule(name: str, new_date, reason: str) -> str:
	"""Staff move a visit in Desk and the customer is told the new date and why. Returns the new visit."""
	visit = frappe.get_doc(VISIT, name)
	visit.check_permission("write")
	if reason not in RESCHEDULE_REASONS:
		frappe.throw(_("Pick a reason for moving the visit."), frappe.ValidationError)
	if getdate(new_date) < getdate():
		frappe.throw(_("The new date has passed."), frappe.ValidationError)
	old_date = get_visit_date_text(getdate(visit.scheduled_date))
	new_visit = move_visit(visit, new_date, reason)
	notify_moved_by_staff(new_visit, old_date, reason)
	return new_visit.name


def notify_moved_by_staff(new_visit, old_date: str, reason: str) -> None:
	new_date = get_visit_date_text(getdate(new_visit.scheduled_date))
	customer_notifications.notify(
		new_visit.customer,
		"Visit Moved",
		_("Visit moved"),
		get_moved_text(old_date, new_date, reason),
		f"/portal/schedule/{new_visit.name}",
		(VISIT, new_visit.name),
	)


def get_moved_text(old_date: str, new_date: str, reason: str) -> str:
	text = _("Sorry, we had to move your visit on {0} to {1}.").format(old_date, new_date)
	# "Other" tells the customer nothing
	return text if reason == "Other" else f"{text} {_('Reason: {0}.').format(_(reason).lower())}"


def decline(name: str, reason: str):
	reason = (reason or "").strip()
	if not reason:
		frappe.throw(_("Give the customer a reason."), frappe.ValidationError)
	visit = get_pending(name)
	visit.update({"customer_request": DECLINED, "decline_reason": reason})
	visit.save()
	visit_change_alerts.close_todos(visit.name)
	notify_reschedule_answered(visit)
	return visit


def get_pending(name: str):
	visit = frappe.get_doc(VISIT, name)
	visit.check_permission("write")
	if visit.customer_request != REQUESTED or visit.status != "Upcoming":
		frappe.throw(_("This visit has no request to move it."), frappe.ValidationError)
	return visit


def notify_reschedule_answered(visit) -> None:
	"""Tells the customer's logins that staff answered: the bell's list and, where allowed, a push (spec 044)."""
	date_text = get_visit_date_text(getdate(visit.scheduled_date))
	is_accepted = visit.customer_request == ACCEPTED
	if is_accepted:
		new_date = get_visit_date_text(
			getdate(frappe.db.get_value(VISIT, visit.rescheduled_to, "scheduled_date"))
		)
		title = _("Visit moved")
		body = _("We have moved your visit as you asked. Your new date is {0}.").format(new_date)
		shown = visit.rescheduled_to
	else:
		title = _("Move request declined")
		body = _("Sorry, we could not move your visit. It stays on {0}. {1}").format(
			date_text, visit.decline_reason
		)
		shown = visit.name
	# Each answer is its own staff action, and one visit can be declined twice (spec 044 Decision 3)
	customer_notifications.notify(
		visit.customer,
		"Visit Moved",
		title,
		body,
		f"/portal/schedule/{shown}",
		(VISIT, shown),
		is_once=False,
	)


CLOSED_BY = {
	"Skipped": _("skipped"),
	"Completed": _("completed"),
	"Rescheduled": _("moved"),
}


def close_request(visit, status: str) -> None:
	"""The visit stopped being Upcoming while a request to move it waited: its ToDos close and the Raven thread says why
	(spec 045 Decision 11). The visit itself no longer shows the request."""
	visit_change_alerts.close_todos(visit.name)
	text = _("The request to move the visit of {0} on {1} is closed: the visit was {2}.").format(
		escape_html(get_customer_name(visit.customer)),
		get_visit_date_text(getdate(visit.scheduled_date)),
		_(CLOSED_BY.get(status, status.lower())),
	)
	visit_change_raven.post(visit, text, visit_change_alerts.get_accepting_users(), is_reply=True)


def describe_skip(visit) -> str:
	return _("{0} skipped the visit of {1}. The crew does not go; the price does not change.").format(
		escape_html(get_customer_name(visit.customer)), get_visit_date_text(getdate(visit.scheduled_date))
	)


def describe_request(visit) -> str:
	text = _("{0} asks to move the visit of {1} to {2}. Accept or decline it on the visit.").format(
		escape_html(get_customer_name(visit.customer)),
		get_visit_date_text(getdate(visit.scheduled_date)),
		get_visit_date_text(getdate(visit.requested_date)),
	)
	# The ToDo and the Raven post are HTML, and the note is the customer's own words
	return f"{text} {_('Note')}: {escape_html(visit.request_note)}" if visit.request_note else text


def get_customer_name(customer: str) -> str:
	return frappe.db.get_value("Customer", customer, "customer_name") or customer
