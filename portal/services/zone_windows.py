"""The time window of a Route Zone (spec 072). A new visit copies it; a visit that already has a time keeps it,
because the customer was told that time."""

import frappe
from frappe import _
from frappe.utils import nowdate, to_timedelta

ZONE = "Route Zone"
VISIT = "Service Visit"
ZONE_FIELDS = ("default_window_start", "default_window_end")
VISIT_FIELDS = ("window_start", "window_end")
NEW_ZONE_WINDOW = ("08:00:00", "12:00:00")


def is_blank(value) -> bool:
	# Midnight is a time, though its timedelta is falsy
	return value is None or value == ""


def validate_zone_window(zone) -> None:
	start, end = (zone.get(field) for field in ZONE_FIELDS)
	if is_blank(start) != is_blank(end):
		frappe.throw(_("Give both a window start and a window end, or neither."))
	if not is_blank(start) and to_timedelta(end) <= to_timedelta(start):
		frappe.throw(_("Window end must be after Window start."))


def get_zone_window(address: str) -> dict:
	"""The visit's two window values from the property's zone, or nothing when either is missing."""
	zone = frappe.db.get_value("Address", address, "custom_route_zone") if address else None
	if not zone:
		return {}
	window = frappe.db.get_value(ZONE, zone, list(ZONE_FIELDS)) or ()
	if len(window) != 2 or any(is_blank(value) for value in window):
		return {}
	return dict(zip(VISIT_FIELDS, window, strict=True))


def copy_to_new_visit(visit) -> None:
	if all(is_blank(visit.get(field)) for field in VISIT_FIELDS):
		visit.update(get_zone_window(visit.address))


def fill_upcoming_visits(zone) -> None:
	"""The zone's visits from today that have no time at all. A time on a visit is never written over."""
	start, end = (zone.get(field) for field in ZONE_FIELDS)
	if is_blank(start) or is_blank(end):
		return
	visit, address = frappe.qb.DocType(VISIT), frappe.qb.DocType("Address")
	names = (
		frappe.qb.from_(visit)
		.join(address)
		.on(address.name == visit.address)
		.select(visit.name)
		.where(address.custom_route_zone == zone.name)
		.where(visit.status == "Upcoming")
		.where(visit.scheduled_date >= nowdate())
		.where(visit.window_start.isnull())
		.where(visit.window_end.isnull())
	).run(pluck="name")
	for name in names:
		frappe.db.set_value(VISIT, name, {"window_start": start, "window_end": end})
