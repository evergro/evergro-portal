import json

import frappe
from frappe import _
from frappe.utils import flt

from portal.services import lawn_shapes, properties

SETTINGS = "Evergro Portal Settings"


class InvalidLocation(frappe.ValidationError):
	pass


def get_map_config() -> dict:
	"""The browser key for Google Maps. It is the same key frappe_paystack uses, kept in the site config."""
	key = frappe.conf.get("google_maps_api_key")
	if not key:
		frappe.throw(_("The map is not set up. Please contact us."), frappe.ValidationError)
	return {"apiKey": key}


def assert_valid_pin(latitude: float, longitude: float) -> None:
	if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
		frappe.throw(_("That pin is not on the map."), InvalidLocation)


def assert_not_verified(address: str) -> None:
	"""Once staff verified the measurement, only staff change it (in Desk), so nobody's work is overwritten."""
	if frappe.db.get_value("Address", address, "custom_lawn_verified"):
		frappe.throw(_("Verified by Evergro. Contact us to change it."), frappe.PermissionError)


def set_location(address: str, latitude, longitude, shapes, customer: str) -> dict:
	"""Saves the pin and the drawn shapes through the Address, whose validate works out both areas and the band.
	The caller checked the address is theirs."""
	assert_not_verified(address)
	latitude, longitude = flt(latitude), flt(longitude)
	assert_valid_pin(latitude, longitude)
	doc = frappe.get_doc("Address", address)
	doc.update(
		{
			"custom_latitude": latitude,
			"custom_longitude": longitude,
			"custom_lawn_shapes": json.dumps(lawn_shapes.get_valid_shapes(shapes)),
		}
	)
	doc.save(ignore_permissions=True)
	return properties.get_property(address, customer)


# Staff who use the maps in Desk: Address (Sales User) and Route Zone (Sales Manager writes it)
DESK_MAP_ROLES = {"Sales User", "Sales Manager", "System Manager"}


def assert_desk_map_user() -> None:
	# only_for is skipped in tests, so the roles are checked here
	if DESK_MAP_ROLES.isdisjoint(frappe.get_roles()):
		raise frappe.PermissionError


def get_desk_map_key() -> str:
	"""The same browser key, for staff on the Address and Route Zone forms in Desk."""
	assert_desk_map_user()
	return get_map_config()["apiKey"]
