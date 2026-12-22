"""Where an Upcoming visit really is, worked out from its date and times (spec 072). No status is added: a visit nobody
closed stays Upcoming for the office, and the customer is not told it is still to come."""

import frappe
from frappe.utils import add_days, getdate, nowdate

VISIT = "Service Visit"
CONFIRMING = "confirming"
ARRIVED = "arrived"


def get_progress(visit) -> str | None:
	"""`confirming`: its day went by, or the crew finished today, and the office has not closed it. `arrived`: the
	crew is there. Else None. Dates are those of the site's time zone."""
	if visit.status != "Upcoming":
		return None
	day, today = getdate(visit.scheduled_date), getdate()
	if day < today:
		return CONFIRMING
	if day == today and visit.arrival_time:
		return CONFIRMING if visit.finish_time else ARRIVED
	return None


def is_recent(visit) -> bool:
	"""Dated today or yesterday (or later): closing it is still news to the customer. Closing older ones is filing."""
	return getdate(visit.scheduled_date) >= add_days(getdate(), -1)


def is_ahead(visit) -> bool:
	"""Still to happen, or happening now: what "Coming up" and "Next visit" may show."""
	return (
		visit.status == "Upcoming"
		and getdate(visit.scheduled_date) >= getdate()
		and get_progress(visit) != CONFIRMING
	)


def get_next_visit_name(customer: str) -> str | None:
	visits = frappe.get_all(
		VISIT,
		filters={"customer": customer, "status": "Upcoming", "scheduled_date": [">=", nowdate()]},
		fields=["name", "status", "scheduled_date", "arrival_time", "finish_time"],
		order_by="scheduled_date asc, window_start asc",
	)
	return next((visit.name for visit in visits if is_ahead(visit)), None)
