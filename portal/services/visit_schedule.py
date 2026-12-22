"""Service Visits made from subscriptions, on the zone's weekday, a few weeks ahead (spec 021).

Safe to run twice: a week (Monday to Sunday) in which the subscription already has a visit, whatever its status, gets none.
"""

import frappe
from frappe import _
from frappe.utils import add_days, getdate

from portal.services import plan_access, plan_pause, public_holidays, sign_up_lock, visit_hold
from portal.services.properties import RUNNING_STATUSES
from portal.services.route_zones import get_first_zone_day
from portal.services.visit_budget import VISITS_FIELD

SETTINGS = "Evergro Portal Settings"
# Visits a month to the weeks between visits (spec 021 Decision 7)
WEEKS_BETWEEN = {4: 1, 2: 2, 1: 4}


def create_visits() -> None:
	"""Daily job. One subscription's failure is logged and the others go on."""
	subscriptions = frappe.get_all(
		"Subscription",
		filters={"custom_create_service_visits": 1, "status": ["in", RUNNING_STATUSES]},
		pluck="name",
	)
	for subscription in subscriptions:
		frappe.db.savepoint("visit_schedule")
		try:
			create_visits_for_subscription(subscription)
		except Exception:
			frappe.db.rollback(save_point="visit_schedule")
			frappe.log_error(title=f"Service visits not created for {subscription}")


def create_visits_for_subscription(name: str, is_announced: bool = True, replacing: tuple = ()) -> list[str]:
	"""Makes the missing visits for one subscription and returns their names. With `is_announced`, the customer is told
	(spec 049 Decision 10); a zone change tells them its own way. The visits in `replacing` do not hold their week: a
	zone change is about to mark them Rescheduled (spec 056)."""
	subscription = frappe.get_doc("Subscription", name)
	# No visit before the sign-up is paid; paying makes them (spec 064)
	if sign_up_lock.is_sign_up_unpaid(subscription.party):
		return []
	# A cancelled plan makes no visit, even from the Create visits now button (spec 067)
	if subscription.status == "Cancelled":
		return []
	zone = get_zone(subscription)
	weekday = frappe.db.get_value("Route Zone", zone, "weekday")
	# A week that has any visit of this subscription, made by hand or moved, gets no second one.
	# The new visit of a reschedule does not count: its own week keeps its regular visit (spec 042).
	visits = frappe.get_all(
		"Service Visit", filters={"subscription": name}, fields=["name", "scheduled_date", "rescheduled_to"]
	)
	moved_to = {visit.rescheduled_to for visit in visits if visit.rescheduled_to}
	days = get_visit_dates(subscription, weekday)
	# A visit moved onto a day of the schedule is that week's visit (a zone change makes them), so it holds the week
	taken = {
		get_week(visit.scheduled_date)
		for visit in visits
		if visit.name not in replacing
		and (visit.name not in moved_to or getdate(visit.scheduled_date) in days)
	}
	crew = get_crew(zone)
	names = [make_visit(subscription, day, crew).name for day in days if get_week(day) not in taken]
	# A held customer is not told that new visits are booked (spec 069)
	if names and is_announced and not visit_hold.is_held(subscription.party):
		from portal.services.notification_events import send_visits_scheduled

		send_visits_scheduled(subscription, names, is_first=not visits)
	return names


def get_week(day) -> tuple[int, int]:
	return getdate(day).isocalendar()[:2]


def get_zone(subscription) -> str:
	address = subscription.get("custom_service_address")
	if not address:
		frappe.throw(_("Subscription {0} has no Service Address.").format(subscription.name))
	zone = frappe.db.get_value("Address", address, "custom_route_zone")
	if not zone:
		frappe.throw(_("Address {0} has no route zone.").format(address))
	return zone


def get_visit_dates(subscription, weekday: str) -> list:
	"""Every visit day from today (or the start) to the horizon, counted from the first zone-day of the subscription."""
	weeks_ahead = frappe.db.get_single_value(SETTINGS, "service_visit_weeks_ahead") or 0
	step = 7 * get_weeks_between(subscription)
	day = get_first_zone_day(weekday, subscription.start_date)
	last = add_days(getdate(), 7 * weeks_ahead)
	if subscription.end_date:
		last = min(last, getdate(subscription.end_date))
	if subscription.get("custom_pending_change_from"):
		# The plan changes on that day, and its visits are made from the new plan (spec 061 Phase 6)
		last = min(last, add_days(getdate(subscription.custom_pending_change_from), -1))
	if subscription.get("cancel_at_period_end"):
		# A cancelled plan keeps its visits to the end of the month already paid (spec 061 Decision 17)
		last = min(last, plan_access.get_paid_until(subscription))
	dates = []
	while day <= last:
		if day >= getdate() and is_open_day(subscription, day):
			dates.append(day)
		day = add_days(day, step)
	return dates


def is_open_day(subscription, day) -> bool:
	"""No visit on a day of the default Company's Holiday List (the winter break is one) or while the plan is paused."""
	return not public_holidays.is_holiday(day) and not plan_pause.is_paused_on(subscription, day)


def get_weeks_between(subscription) -> int:
	visits = max(
		frappe.db.get_value("Subscription Plan", row.plan, VISITS_FIELD) or 0 for row in subscription.plans
	)
	if visits not in WEEKS_BETWEEN:
		frappe.throw(
			_("Subscription {0}: {1} visits a month cannot be put on a weekday. Use 4, 2 or 1.").format(
				subscription.name, visits
			)
		)
	return WEEKS_BETWEEN[visits]


def get_crew(zone: str) -> list[str]:
	group = frappe.db.get_value("Route Zone", zone, "crew")
	if not group:
		return []
	return frappe.get_all("Employee Group Table", filters={"parent": group}, pluck="employee", order_by="idx")


def make_visit(subscription, day, crew: list[str]):
	return frappe.get_doc(
		{
			"doctype": "Service Visit",
			"customer": subscription.party,
			"address": subscription.custom_service_address,
			"subscription": subscription.name,
			"scheduled_date": day,
			"status": "Upcoming",
			"crew": [{"employee": employee} for employee in crew],
		}
	).insert(ignore_permissions=True)
