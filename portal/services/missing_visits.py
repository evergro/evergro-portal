"""A paid week with no visit made at all (spec 061 Decision 30): a ToDo for staff.

The visit credit only sees a visit that exists and was missed. If the generator failed for a subscription there is no
visit to see, so nobody would be credited and nobody would know. The daily check walks the weeks the generator should
have filled and asks staff to look at each gap. Safe to run twice: one ToDo for each plan and week, even after staff
close it."""

import frappe
from frappe import _
from frappe.utils import add_days, getdate

from portal.services import closures, plan_access, plan_pause, visit_schedule
from portal.services.properties import RUNNING_STATUSES
from portal.services.route_zones import get_first_zone_day
from portal.services.visit_change_alerts import get_accepting_users
from portal.services.visit_credit import get_week_start

VISIT = "Service Visit"


def get_expected_days(subscription, oldest, newest) -> list:
	"""The days the generator would give a visit between the two dates, outside any closure or pause."""
	zone = visit_schedule.get_zone(subscription)
	weekday = frappe.db.get_value("Route Zone", zone, "weekday")
	step = 7 * visit_schedule.get_weeks_between(subscription)
	last = min(newest, getdate(subscription.end_date or newest))
	if subscription.get("cancel_at_period_end"):
		last = min(last, plan_access.get_paid_until(subscription))
	if subscription.get("custom_pending_change_from"):
		last = min(last, add_days(getdate(subscription.custom_pending_change_from), -1))
	days, day = [], get_first_zone_day(weekday, subscription.start_date)
	while day <= last:
		if day >= oldest and visit_schedule.is_open_day(subscription, day):
			days.append(day)
		day = add_days(day, step)
	return days


def get_missing_weeks(subscription) -> list:
	"""Week starts that ended, within the look-back days, where a visit was due and the subscription has none."""
	newest = add_days(get_week_start(getdate()), -1)
	oldest = add_days(getdate(), -(plan_access.get_setting("visit_credit_look_back_days") or 35))
	visits = frappe.get_all(VISIT, filters={"subscription": subscription.name}, pluck="scheduled_date")
	covered = {visit_schedule.get_week(day) for day in visits}
	return [
		get_week_start(day)
		for day in get_expected_days(subscription, oldest, newest)
		if visit_schedule.get_week(day) not in covered
		and not closures.overlaps_closure(get_week_start(day), add_days(get_week_start(day), 6))
	]


def get_description(subscription, week_start) -> str:
	return _("No visit was made for {0} in the week of {1}. Make the visit or credit the week.").format(
		subscription.name, plan_access.get_date_text(week_start)
	)


def check_for_missing_visits() -> None:
	"""Daily job. One subscription's failure is logged and the others go on."""
	for name in frappe.get_all(
		"Subscription",
		filters={
			"custom_create_service_visits": 1,
			"status": ["in", RUNNING_STATUSES],
			"party_type": "Customer",
		},
		pluck="name",
		order_by="name asc",
	):
		try:
			subscription = frappe.get_doc("Subscription", name)
			for week_start in get_missing_weeks(subscription):
				make_todos(subscription, week_start)
		except Exception:
			frappe.log_error(title=f"Missing visit check failed for {name}")


def make_todos(subscription, week_start) -> None:
	description = get_description(subscription, week_start)
	filters = {
		"reference_type": "Subscription",
		"reference_name": subscription.name,
		"description": description,
	}
	if frappe.db.exists("ToDo", filters):
		return
	for user in get_accepting_users():
		frappe.get_doc({"doctype": "ToDo", "allocated_to": user, "priority": "High", **filters}).insert(
			ignore_permissions=True
		)
