"""Everything the Map view of Route Zone draws (spec 051): every zone, every customer property with a pin and every
waitlisted property with a pin. Staff only."""

import json

import frappe
from frappe.utils import flt

from portal.services import route_zones, waitlist, zone_properties

ADDRESS_FIELDS = (
	"name",
	"address_line1",
	"address_line2",
	"city",
	"custom_route_zone",
	"custom_latitude",
	"custom_longitude",
)


def get_zone_map() -> dict:
	zone_properties.assert_staff()
	frappe.has_permission("Route Zone", "read", throw=True)
	properties = get_properties()
	waiting = get_waiting({row["address"] for row in properties})
	return {"zones": get_zones(properties, waiting), "properties": properties, "waiting": waiting}


def get_zones(properties: list[dict], waiting: list[dict]) -> list[dict]:
	"""Properties are counted by their Route Zone; waiting people by whether their pin is inside the area."""
	zones = frappe.get_list(
		"Route Zone",
		fields=["name", "weekday", "crew", "is_active", "boundary"],
		order_by="name",
		limit_page_length=0,
	)
	result = []
	for zone in zones:
		boundary = json.loads(zone.boundary) if zone.boundary else []
		result.append(
			{
				"name": zone.name,
				"weekday": zone.weekday,
				"crew": zone.crew,
				"is_active": zone.is_active,
				"boundary": boundary,
				"property_count": sum(row["zone"] == zone.name for row in properties),
				"waiting_count": sum(
					bool(boundary) and route_zones.is_inside(row, boundary) for row in waiting
				),
			}
		)
	return result


def get_properties() -> list[dict]:
	"""One row for each enabled customer Address with a pin, with or without a running subscription."""
	customers = get_address_customers()
	subscriptions = zone_properties.get_running_subscriptions()
	rows = []
	for address in get_pinned_addresses(list(customers)):
		subscription = subscriptions.get(address.name)
		customer = subscription.party if subscription else customers[address.name]
		rows.append(
			{
				**get_place(address),
				"customer": customer,
				"customer_name": frappe.get_cached_value("Customer", customer, "customer_name"),
				"zone": address.custom_route_zone,
				"subscription": subscription.name if subscription else None,
			}
		)
	return rows


def get_address_customers() -> dict:
	links = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "link_doctype": "Customer"},
		fields=["parent", "link_name"],
		order_by="creation desc",
	)
	return {link.parent: link.link_name for link in links}


def get_pinned_addresses(names: list[str]) -> list[dict]:
	addresses = frappe.get_all(
		"Address",
		filters={"name": ["in", names or [""]], "disabled": 0},
		fields=list(ADDRESS_FIELDS),
		order_by="name",
	)
	return [address for address in addresses if zone_properties.has_pin(address)]


def get_waiting(customer_addresses: set) -> list[dict]:
	"""Waitlisted leads' pinned properties. An Address that already belongs to a customer shows as the customer's."""
	leads = {
		place.address: place.lead
		for place in waitlist.get_waiting_properties()
		if place.address not in customer_addresses
	}
	return [
		{
			**get_place(address),
			"lead": leads[address.name],
			"lead_name": frappe.get_cached_value(waitlist.LEAD, leads[address.name], "lead_name"),
		}
		for address in get_pinned_addresses(list(leads))
	]


def get_place(address) -> dict:
	line = ", ".join(filter(None, (address.address_line1, address.address_line2, address.city)))
	return {
		"address": address.name,
		"address_line": line,
		"lat": flt(address.custom_latitude),
		"lng": flt(address.custom_longitude),
	}
