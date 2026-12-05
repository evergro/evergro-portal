"""Route zones: which zone a property is in, and the next zone-day with room (spec 021)."""

import json

import frappe
from frappe.utils import add_days, getdate

from portal.services import property_location, public_holidays

ZONE = "Route Zone"
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def is_inside(point: dict, path: list[dict]) -> bool:
	"""Ray casting on latitude and longitude: exact enough for a zone a few kilometres wide."""
	inside = False
	previous = path[-1]
	for current in path:
		crosses = (current["lat"] > point["lat"]) != (previous["lat"] > point["lat"])
		if crosses:
			slope = (previous["lng"] - current["lng"]) / (previous["lat"] - current["lat"])
			if point["lng"] < current["lng"] + slope * (point["lat"] - current["lat"]):
				inside = not inside
		previous = current
	return inside


def get_zone_for_point(latitude: float, longitude: float) -> str | None:
	"""The active zone whose boundary holds the point, the first by name when two overlap."""
	point = {"lat": latitude, "lng": longitude}
	zones = frappe.get_all(
		ZONE,
		filters={"is_active": 1, "boundary": ["is", "set"]},
		fields=["name", "boundary"],
		order_by="name",
	)
	return next((zone.name for zone in zones if is_inside(point, json.loads(zone.boundary))), None)


def get_outlines() -> list[dict]:
	"""Every active zone with a boundary, drawn faint on the zone map in Desk (spec 030). Staff only."""
	property_location.assert_desk_map_user()
	zones = frappe.get_all(
		ZONE,
		filters={"is_active": 1, "boundary": ["is", "set"]},
		fields=["name", "weekday", "boundary"],
		order_by="name",
	)
	return [
		{"name": zone.name, "weekday": zone.weekday, "boundary": json.loads(zone.boundary)} for zone in zones
	]


def set_address_zone(address, method=None) -> None:
	"""Address validate hook: a zone set by hand stays; an empty one fills from the pin."""
	if address.get("custom_route_zone") or not (
		address.get("custom_latitude") and address.get("custom_longitude")
	):
		return
	address.custom_route_zone = get_zone_for_point(address.custom_latitude, address.custom_longitude)


def get_first_zone_day(zone_weekday: str, on_or_after) -> object:
	start = getdate(on_or_after)
	return add_days(start, (WEEKDAYS.index(zone_weekday) - start.weekday()) % 7)


def get_next_open_day(zone: str, after=None) -> object:
	"""The first zone-day after the given date that is not a public holiday (spec 048) and whose visits in the zone are
	under its capacity. 0 means no limit."""
	weekday, capacity = frappe.db.get_value(ZONE, zone, ["weekday", "capacity_per_day"])
	day = get_first_zone_day(weekday, add_days(after or getdate(), 1))
	while public_holidays.is_holiday(day) or (capacity and get_visit_count(zone, day) >= capacity):
		day = add_days(day, 7)
	return day


def get_visit_count(zone: str, day) -> int:
	return frappe.db.sql(
		"""select count(*) from `tabService Visit` visit
		join `tabAddress` address on address.name = visit.address
		where address.custom_route_zone = %s and visit.scheduled_date = %s and visit.status = 'Upcoming'""",
		(zone, day),
	)[0][0]
