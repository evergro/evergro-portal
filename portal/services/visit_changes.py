"""A customer skips a visit or asks to move it; staff accept or decline the move in Desk (spec 042).

The portal API checks that the visit is the session customer's before it calls `skip` or `request_reschedule`, so
those two save with `ignore_permissions` (a customer can only read a visit). Staff answers check write permission."""

import re
from datetime import datetime, timedelta

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, now_datetime, to_timedelta

from portal.services import visit_change_alerts
from portal.services.push import get_customer_users
from portal.services.serializers import get_visit_date_text

SETTINGS = "Evergro Portal Settings"
VISIT = "Service Visit"
SKIPPED = "Skipped by customer"
REQUESTED = "Reschedule requested"
ACCEPTED = "Reschedule accepted"
DECLINED = "Reschedule declined"
MAX_NOTE_LENGTH = 500
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def get_start(visit) -> datetime:
	"""The visit starts at its window's start, or at midnight when it has no window (Decision 3)."""
	midnight = datetime.combine(getdate(visit.scheduled_date), datetime.min.time())
	return midnight + to_timedelta(visit.window_start or "00:00:00")


def is_before_cut_off(visit, setting: str) -> bool:
	if visit.status != "Upcoming":
		return False
	hours = cint(frappe.db.get_single_value(SETTINGS, setting))
	return now_datetime() < get_start(visit) - timedelta(hours=hours)


def can_skip(visit) -> bool:
	return is_before_cut_off(visit, "skip_cut_off_hours")


def get_reschedule_dates(visit) -> list:
	"""Weekdays from tomorrow to the end of the window, without days the customer already has a visit (Decision 5)."""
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
	visit_change_alerts.alert_staff(visit, describe_skip(visit))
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
	return visit


def parse_date(value) -> datetime.date:
	if not ISO_DATE.match(str(value or "")):
		frappe.throw(_("Pick one of the dates offered."), frappe.ValidationError)
	return getdate(value)


def accept(name: str) -> str:
	"""Makes the new visit on the asked date and marks the original Rescheduled. Returns the new visit."""
	visit = get_pending(name)
	if getdate(visit.requested_date) <= getdate():
		frappe.throw(_("The requested date has passed. Decline the request instead."), frappe.ValidationError)
	new_visit = frappe.get_doc(
		{
			"doctype": VISIT,
			"scheduled_date": visit.requested_date,
			**{field: visit.get(field) for field in ("customer", "address", "subscription", "service")},
			**{field: visit.get(field) for field in ("window_start", "window_end")},
			"crew": [{"employee": member.employee} for member in visit.crew],
		}
	).insert()
	visit.update(
		{
			"status": "Rescheduled",
			"rescheduled_to": new_visit.name,
			"reason": _("Moved to {0} at your request.").format(
				get_visit_date_text(getdate(new_visit.scheduled_date))
			),
			"customer_request": ACCEPTED,
		}
	)
	visit.save()
	visit_change_alerts.close_todos(visit.name)
	notify_reschedule_answered(visit)
	return new_visit.name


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
	"""Tells the customer's logins that staff answered. Spec 044 adds the push here; the log is its list's source."""
	accepted = visit.customer_request == ACCEPTED
	date_text = get_visit_date_text(getdate(visit.scheduled_date))
	if accepted:
		new_date = get_visit_date_text(
			getdate(frappe.db.get_value(VISIT, visit.rescheduled_to, "scheduled_date"))
		)
		subject = _("Your visit moves to {0}").format(new_date)
		body = _("We moved your visit of {0} to {1}, as you asked.").format(date_text, new_date)
	else:
		subject = _("We couldn't move your visit")
		body = _("Your visit stays on {0}. {1}").format(date_text, visit.decline_reason)
	for user in get_customer_users(visit.customer):
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"for_user": user,
				# Alert: Frappe sends no email for it; the customer's notification settings own email
				"type": "Alert",
				"subject": subject,
				"email_content": body,
				"document_type": VISIT,
				"document_name": visit.rescheduled_to if accepted else visit.name,
			}
		).insert(ignore_permissions=True)


def describe_skip(visit) -> str:
	return _("{0} skipped the visit of {1}. The crew does not go; the price does not change.").format(
		get_customer_name(visit.customer), get_visit_date_text(getdate(visit.scheduled_date))
	)


def describe_request(visit) -> str:
	text = _("{0} asks to move the visit of {1} to {2}. Accept or decline it on the visit.").format(
		get_customer_name(visit.customer),
		get_visit_date_text(getdate(visit.scheduled_date)),
		get_visit_date_text(getdate(visit.requested_date)),
	)
	return f"{text} {_('Note')}: {visit.request_note}" if visit.request_note else text


def get_customer_name(customer: str) -> str:
	return frappe.db.get_value("Customer", customer, "customer_name") or customer
