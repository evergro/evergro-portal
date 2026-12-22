"""Which properties are in which zone (spec 034): the Properties by zone report and the pins on the zone map.

A property here is an Address that a running subscription serves (`custom_service_address`)."""

import json

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate

from portal.services import sign_up_lock
from portal.services.properties import RUNNING_STATUSES
from portal.services.visit_budget import VISITS_FIELD

STAFF_ROLES = ("Sales User", "Sales Manager", "System Manager")
ADDRESS_FIELDS = [
	"name",
	"address_line1",
	"custom_route_zone",
	"custom_latitude",
	"custom_longitude",
	"custom_lawn_verified",
]
SUBSCRIPTION_FIELDS = [
	"name",
	"party",
	"custom_service_address as address",
	"custom_create_service_visits as is_ticked",
]


def assert_staff() -> None:
	# only_for is skipped in tests, so the roles are checked here as well
	if not set(STAFF_ROLES) & set(frappe.get_roles()):
		raise frappe.PermissionError(_("Only staff can see the properties of a zone."))


def get_all_running_subscriptions() -> list:
	return frappe.get_all(
		"Subscription",
		filters={"party_type": "Customer", "status": ["in", RUNNING_STATUSES]},
		fields=SUBSCRIPTION_FIELDS,
		order_by="start_date asc, creation asc",
	)


def get_running_subscriptions() -> dict:
	"""Address name to its running subscription, the oldest one when it has several."""
	rows = {}
	for subscription in get_all_running_subscriptions():
		if subscription.address:
			rows.setdefault(subscription.address, subscription)
	return rows


def get_missing(party: str, address, is_ticked) -> list[str]:
	"""What has to be in place before visits can be made for a plan, empty when nothing is. The one list, shown on the
	Subscription and in Properties by zone. `address` is the Service Address's row, or None."""
	checks = (
		(_("Service Address"), address),
		(_("Map pin"), address and has_pin(address)),
		(_("Route zone"), address and address.custom_route_zone),
		(_("Verified drawing"), address and cint(address.custom_lawn_verified)),
		(_("Create service visits ticked"), cint(is_ticked)),
		# No visit before a sign-up has paid (spec 064)
		(_("First payment"), not sign_up_lock.is_sign_up_unpaid(party)),
	)
	return [label for label, is_there in checks if not is_there]


def get_address_row(address: str | None):
	return address and frappe.db.get_value("Address", address, ADDRESS_FIELDS, as_dict=True)


def get_missing_for(subscription) -> list[str]:
	"""For a Subscription document, running or not."""
	return get_missing(
		subscription.party,
		get_address_row(subscription.get("custom_service_address")),
		subscription.get("custom_create_service_visits"),
	)


def get_property_rows(zone: str | None = None) -> list[dict]:
	"""One row per Address with a running subscription, the first subscription when it has several."""
	rows = get_running_subscriptions()
	addresses = {
		row.name: row
		for row in frappe.get_all(
			"Address", filters={"name": ["in", list(rows) or [""]]}, fields=ADDRESS_FIELDS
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
		"missing": ", ".join(get_missing(subscription.party, address, subscription.is_ticked)),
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


def get_unlisted_rows(listed: set[str]) -> list[dict]:
	"""Running plans with something missing that have no property row of their own: no Service Address, or a second
	plan on a property."""
	rows = []
	for subscription in get_all_running_subscriptions():
		if subscription.name in listed:
			continue
		address = get_address_row(subscription.address)
		missing = get_missing(subscription.party, address, subscription.is_ticked)
		if not missing:
			continue
		if address:
			rows.append(get_row(address, subscription))
		else:
			rows.append(
				{
					"address": None,
					"address_line": None,
					"customer": subscription.party,
					"subscription": subscription.name,
					"missing": ", ".join(missing),
					"zone": None,
					"has_pin": 0,
					"is_verified": 0,
				}
			)
	return rows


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


def get_pins(zone: str | None = None) -> dict:
	"""The zone map's pins (Decision 2): the zone's served properties (green) and every waitlisted lead's pin (amber), so
	a shape drawn over a waiting person shows them before the zone is saved; the browser counts the ones inside the
	shape. A new zone has no properties. Points only, no names: the map shows where, the report shows who."""
	assert_staff()
	properties = []
	if zone:
		frappe.get_doc("Route Zone", zone).check_permission("read")
		properties = [
			{"lat": row["latitude"], "lng": row["longitude"]}
			for row in get_property_rows(zone)
			if row["has_pin"]
		]
	from portal.services import waitlist

	waiting = [
		{"lat": flt(place.latitude), "lng": flt(place.longitude)}
		for place in waitlist.get_waiting_properties()
		if place.latitude and place.longitude
	]
	return {"properties": properties, "waiting": waiting}
