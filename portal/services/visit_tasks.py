"""The tasks of a Service Visit come from the items of its subscription's plan (spec 056).

Each plan row is one service the customer pays for, so a plan without an add-on brings none of its tasks. An item's
task lines are its `custom_visit_tasks` rows."""

import frappe
from frappe.utils import get_first_day, get_last_day, getdate, now_datetime

from portal.services.properties import RUNNING_STATUSES
from portal.services.visit_budget import VISITS_FIELD

VISIT = "Service Visit"
TASK = "Service Visit Task"
ITEM_FIELD = "custom_visit_tasks"
LIVE_STATUSES = ("Upcoming", "Completed")


def get_tasks(subscription: str, scheduled_date, visit_name: str | None = None) -> list[str]:
	"""The task lines for a visit of the subscription on the date, without repeats, in plan order."""
	rows = frappe.get_doc("Subscription", subscription).plans
	plans = [
		(frappe.db.get_value("Subscription Plan", row.plan, ["item", VISITS_FIELD], as_dict=True))
		for row in rows
	]
	if not plans:
		return []
	every_visit = max(plan.get(VISITS_FIELD) or 0 for plan in plans)
	is_first = is_first_visit_of_month(subscription, scheduled_date, visit_name)
	tasks = []
	for plan in plans:
		if (plan.get(VISITS_FIELD) or 0) >= every_visit or is_first:
			tasks += get_item_tasks(plan.item)
	return list(dict.fromkeys(tasks))


def get_item_tasks(item: str) -> list[str]:
	return frappe.get_all(
		TASK,
		filters={"parent": item, "parenttype": "Item", "parentfield": ITEM_FIELD},
		pluck="task",
		order_by="idx asc",
	)


def is_first_visit_of_month(subscription: str, scheduled_date, visit_name: str | None) -> bool:
	"""No other live visit of the subscription earlier in the calendar month. A skipped or moved visit does not count,
	so the next one takes the monthly work."""
	day = getdate(scheduled_date)
	earlier = frappe.get_all(
		VISIT,
		filters={
			"subscription": subscription,
			"status": ["in", LIVE_STATUSES],
			"scheduled_date": ["between", [get_first_day(day), day]],
			"name": ["!=", visit_name or ""],
		},
		fields=["scheduled_date"],
	)
	return not any(getdate(visit.scheduled_date) < day for visit in earlier)


def fill(visit) -> None:
	"""A new visit with no tasks of its own gets the plan's. A copy of another visit brings its tasks."""
	if visit.is_new() and visit.subscription and not visit.tasks:
		for task in get_tasks(visit.subscription, visit.scheduled_date):
			visit.append("tasks", {"task": task})


def refresh_for_subscription(subscription, method=None) -> None:
	"""Subscription on_update: the tasks of future Upcoming visits follow the plan. Past, Completed, Skipped and
	Rescheduled visits are history and stay as they are."""
	if subscription.status not in RUNNING_STATUSES:
		return
	refresh_future_visits(subscription.name)


def refresh_future_visits(subscription: str) -> int:
	"""Returns how many visits changed."""
	names = frappe.get_all(
		VISIT,
		filters={"subscription": subscription, "status": "Upcoming", "scheduled_date": [">=", getdate()]},
		pluck="name",
	)
	return sum(refresh_visit(name) for name in names)


def refresh_visit(name: str) -> bool:
	visit = frappe.get_doc(VISIT, name)
	tasks = get_tasks(visit.subscription, visit.scheduled_date, visit.name)
	if tasks == [row.task for row in visit.tasks]:
		return False
	# Written to the rows, not through save: a plan change must not rerun the visit's budget checks
	frappe.db.delete(TASK, {"parent": name, "parenttype": VISIT, "parentfield": "tasks"})
	visit.set("tasks", [])
	for task in tasks:
		visit.append("tasks", {"task": task}).db_insert()
	frappe.db.set_value(VISIT, name, "modified", now_datetime(), update_modified=False)
	return True
