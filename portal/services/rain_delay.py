"""Staff mark a zone's day rained off (spec 061 Decisions 18, 30 and 32).

Every upcoming visit of the zone that day moves to the zone's catch-up day in the same week. When that is not possible
(the rained-off day is the catch-up day or after it, or the catch-up day is in the winter rest) the visit goes to the next
open day, never into a closure. Each customer is told the new date by email and WhatsApp. A visit never changes its
date: the original is marked Rescheduled and a new one is made (spec 056)."""

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate

from portal.services import (
	closures,
	customer_notifications,
	message_blocks,
	property_quotation,
	route_zones,
	visit_changes,
)
from portal.services.route_zones import WEEKDAYS
from portal.services.serializers import get_visit_date_text

REASON = "Moved because of rain."


def get_catch_up_day(zone: str, day):
	"""The zone's catch-up day in the same Monday-to-Sunday week as `day`, when it is after `day` and open."""
	weekday = frappe.db.get_value("Route Zone", zone, "catch_up_weekday") or "Friday"
	monday = add_days(getdate(day), -getdate(day).weekday())
	catch_up = add_days(monday, WEEKDAYS.index(weekday))
	return catch_up if catch_up > getdate(day) and not closures.is_closed(catch_up) else None


def get_open_day_after(zone: str, day):
	"""The next open zone-day after `day` that is outside every closure."""
	target = route_zones.get_next_open_day(zone, after=day)
	while closures.is_closed(target):
		target = route_zones.get_next_open_day(zone, after=add_days(closures.get_first_open_day(target), -1))
	return target


def get_new_day(zone: str, day) -> tuple:
	"""The day a rained-off visit moves to, and whether it is still the same week."""
	catch_up = get_catch_up_day(zone, day)
	if catch_up:
		return catch_up, True
	return get_open_day_after(zone, day), False


def get_rained_off_visits(zone: str, day) -> list[str]:
	return frappe.db.sql_list(
		"""select visit.name from `tabService Visit` visit
		join `tabAddress` address on address.name = visit.address
		where address.custom_route_zone = %s and visit.scheduled_date = %s and visit.status = 'Upcoming'
		order by visit.name""",
		(zone, getdate(day)),
	)


def mark_day_rained_off(zone: str, day) -> dict:
	"""Staff only. Safe to run twice: a moved visit is no longer Upcoming that day."""
	property_quotation.assert_staff()
	frappe.has_permission("Service Visit", "write", throw=True)
	if getdate(day) < getdate():
		frappe.throw(_("Pick today or a later day."))
	target, is_same_week = get_new_day(zone, day)
	names = get_rained_off_visits(zone, day)
	moved = [move(name, target) for name in names]
	if moved and not is_same_week:
		add_catch_up_hours(moved)
	return {"moved": len(moved), "newDay": str(target), "isSameWeek": is_same_week}


def move(name: str, target) -> str:
	visit = frappe.get_doc("Service Visit", name)
	old_date = get_visit_date_text(getdate(visit.scheduled_date))
	new_visit = visit_changes.move_visit(visit, target, REASON)
	tell_customer(new_visit, old_date)
	return new_visit.name


def add_catch_up_hours(names: list[str]) -> None:
	"""A rained-off week that spills into the next gives that week's visits more time to clear the backlog."""
	extra = flt(frappe.db.get_single_value("Evergro Portal Settings", "catch_up_extra_crew_hours"))
	if not extra:
		return
	for name in names:
		budget = flt(frappe.db.get_value("Service Visit", name, "budgeted_hours"))
		frappe.db.set_value("Service Visit", name, "budgeted_hours", budget + flt(extra / len(names), 2))


def tell_customer(visit, old_date: str) -> None:
	new_date = get_visit_date_text(getdate(visit.scheduled_date))
	customer_notifications.notify(
		visit.customer,
		"Visit Rain Delay",
		_("Visit moved because of rain"),
		_("Rain stopped us on {0}. Your visit is now on {1}. You do not need to do anything.").format(
			old_date, new_date
		),
		f"/portal/schedule/{visit.name}",
		("Service Visit", visit.name),
		whatsapp_values={
			"old_date": old_date,
			"new_date": new_date,
			"link": message_blocks.get_portal_link(f"/portal/schedule/{visit.name}"),
		},
	)
