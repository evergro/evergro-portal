"""The winter rest (spec 061 Decision 25): dates the crew does not visit, kept in Evergro Portal Settings.

A visit day inside a closure is never generated. A visit that already sits in one is marked Skipped and never deleted
(spec 056)."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate

SETTINGS = "Evergro Portal Settings"
VISIT = "Service Visit"
REASON = _("Winter rest: the crew takes a short break.")


def get_closures() -> list[tuple]:
	"""(from, to) for each closure, both days included."""
	rows = frappe.get_all(
		"Service Closure",
		filters={"parent": SETTINGS, "parenttype": SETTINGS},
		fields=["from_date", "to_date"],
		order_by="from_date asc",
	)
	return [(getdate(row.from_date), getdate(row.to_date)) for row in rows]


def get_closure_ranges() -> list[dict]:
	"""The closures the portal calendar draws, as ISO dates: those that ended within the last year or are still to come."""
	oldest = add_days(getdate(), -365)
	return [{"from": str(start), "to": str(end)} for start, end in get_closures() if end >= oldest]


def is_closed(day) -> bool:
	return any(start <= getdate(day) <= end for start, end in get_closures())


def overlaps_closure(start, end) -> bool:
	"""True when any day from start to end (both included) is in a closure."""
	return any(
		getdate(start) <= closed_end and closed_start <= getdate(end)
		for closed_start, closed_end in get_closures()
	)


def get_first_open_day(day):
	"""The day itself, or the day after the closure that holds it."""
	day = getdate(day)
	for start, end in get_closures():
		if start <= day <= end:
			day = add_days(end, 1)
	return day


def get_catch_up_minutes(day) -> int:
	"""Extra minutes a stop gets in the first rounds after a closure, when the grass is long (spec 061 Decision 29). A
	round is a week: the first `catch_up_round_count` weeks after the last closed day."""
	minutes = cint(frappe.db.get_single_value(SETTINGS, "catch_up_extra_minutes_per_stop"))
	rounds = cint(frappe.db.get_single_value(SETTINGS, "catch_up_round_count"))
	day = getdate(day)
	is_catch_up = any(end < day <= add_days(end, 7 * rounds) for _start, end in get_closures())
	return minutes if is_catch_up else 0


def skip_visits_in_closures() -> None:
	"""Daily job. Safe to run twice: only an Upcoming visit changes, and it changes once."""
	for start, end in get_closures():
		names = frappe.get_all(
			VISIT,
			filters={"status": "Upcoming", "scheduled_date": ["between", [start, end]]},
			pluck="name",
			order_by="scheduled_date asc",
		)
		for name in names:
			skip_visit(name, REASON)


def skip_visit(name: str, reason: str) -> None:
	"""Through the document, so a waiting request to move the visit is closed the usual way."""
	visit = frappe.get_doc(VISIT, name)
	visit.update({"status": "Skipped", "reason": reason})
	visit.save(ignore_permissions=True)
