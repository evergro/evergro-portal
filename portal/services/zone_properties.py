"""Which properties are in which zone (spec 034): the Properties by zone report and the pins on the zone map.

A property here is an Address that a running subscription serves (`custom_service_address`)."""

import json

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate

from portal.services.properties import RUNNING_STATUSES
from portal.services.visit_budget import VISITS_FIELD

STAFF_ROLES = ("Sales User", "Sales Manager", "System Manager")


def assert_staff() -> None:
	# only_for is skipped in tests, so the roles are checked here as well
	if not set(STAFF_ROLES) & set(frappe.get_roles()):
		raise frappe.PermissionError(_("Only staff can see the properties of a zone."))


def get_running_subscriptions() -> dict:
	"""Address name to its running subscription, the oldest one when it has several."""
	subscriptions = frappe.get_all(
		"Subscription",
		filters={"status": ["in", RUNNING_STATUSES], "custom_service_address": ["is", "set"]},
		fields=["name", "party", "custom_service_address as address"],
		order_by="start_date asc",
	)
	rows = {}
	for subscription in subscriptions:
		rows.setdefault(subscription.address, subscription)
	return rows


def get_property_rows(zone: str | None = None) -> list[dict]:
	"""One row per Address with a running subscription, the first subscription when it has several."""
	rows = get_running_subscriptions()
	addresses = {
		row.name: row
		for row in frappe.get_all(
			"Address",
			filters={"name": ["in", list(rows) or [""]]},
			fields=[
				"name",
				"address_line1",
				"custom_route_zone",
				"custom_latitude",
				"custom_longitude",
				"custom_lawn_verified",
			],
		)
	}
	result = [
		get_row(addresses[address], subscription)
		for address, subscription in rows.items()
		if address in addresses
	]
	return [row for row in result if not zone or row["zone"] == zone]


def get_row(address, subscription) -> dict:
	zone = address.custom_route_zone
	return {
		"address": address.name,
		"address_line": address.address_line1,
		"customer": subscription.party,
		"subscription": subscription.name,
		"zone": zone,
		"weekday": frappe.get_cached_value("Route Zone", zone, "weekday") if zone else None,
		"has_pin": int(has_pin(address)),
		"latitude": flt(address.custom_latitude),
		"longitude": flt(address.custom_longitude),
		"is_verified": cint(address.custom_lawn_verified),
		"visits_per_month": get_visits_per_month(subscription.name),
		"next_visit": get_next_visit(subscription.name),
	}


def has_pin(address) -> bool:
	return bool(flt(address.custom_latitude) and flt(address.custom_longitude))


def get_visits_per_month(subscription: str) -> int:
	plans = frappe.get_all("Subscription Plan Detail", filters={"parent": subscription}, pluck="plan")
	return max(
		(cint(frappe.get_cached_value("Subscription Plan", plan, VISITS_FIELD)) for plan in plans), default=0
	)


def get_next_visit(subscription: str):
	dates = frappe.get_all(
		"Service Visit",
		filters={"subscription": subscription, "status": "Upcoming", "scheduled_date": [">=", getdate()]},
		pluck="scheduled_date",
		order_by="scheduled_date asc",
		limit=1,
	)
	return dates[0] if dates else None


def get_zone_counts(rows: list[dict]) -> list[dict]:
	"""Each active zone's properties against its capacity a day, for the report's footer."""
	zones = frappe.get_all(
		"Route Zone",
		filters={"is_active": 1},
		fields=["name", "weekday", "capacity_per_day"],
		order_by="name",
	)
	return [
		{
			"zone": zone.name,
			"weekday": zone.weekday,
			"count": sum(1 for row in rows if row["zone"] == zone.name),
			"capacity": cint(zone.capacity_per_day),
		}
		for zone in zones
	]


def get_pins(zone: str) -> dict:
	"""The zone map's pins (Decision 2): its served properties (green) and the waitlisted leads inside it (amber).
	Points and counts only, no names: the map shows where, the report shows who."""
	assert_staff()
	frappe.get_doc("Route Zone", zone).check_permission("read")
	properties = [
		{"lat": row["latitude"], "lng": row["longitude"]} for row in get_property_rows(zone) if row["has_pin"]
	]
	boundary = frappe.db.get_value("Route Zone", zone, "boundary")
	waiting = []
	if boundary:
		from portal.services import route_zones, waitlist

		path = json.loads(boundary)
		waiting = [
			{"lat": flt(place.latitude), "lng": flt(place.longitude)}
			for place in waitlist.get_waiting_properties()
			if place.latitude
			and place.longitude
			and route_zones.is_inside({"lat": flt(place.latitude), "lng": flt(place.longitude)}, path)
		]
	return {"properties": properties, "waiting": waiting}
