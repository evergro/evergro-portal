import frappe
from frappe import _
from frappe.utils import flt

from portal.services import properties

SETTINGS = "Evergro Portal Settings"


class InvalidLocation(frappe.ValidationError):
	pass


def get_map_config() -> dict:
	"""The browser key for Google Maps. It is the same key frappe_paystack uses, kept in the site config."""
	key = frappe.conf.get("google_maps_api_key")
	if not key:
		frappe.throw(_("The map is not set up. Please contact us."), frappe.ValidationError)
	return {"apiKey": key}


def assert_valid_location(latitude: float, longitude: float, lawn_area: float) -> None:
	if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
		frappe.throw(_("That pin is not on the map."), InvalidLocation)
	largest = frappe.db.get_single_value(SETTINGS, "max_lawn_area")
	if not 0 < lawn_area <= largest:
		frappe.throw(_("Draw a lawn between 1 and {0} square metres.").format(largest), InvalidLocation)


def set_location(address: str, latitude, longitude, lawn_area, customer: str) -> dict:
	"""Saves the pin and the lawn through the Address, so its band follows. The caller checked the address is theirs."""
	latitude, longitude, lawn_area = flt(latitude), flt(longitude), flt(lawn_area)
	assert_valid_location(latitude, longitude, lawn_area)
	doc = frappe.get_doc("Address", address)
	doc.update(
		{"custom_latitude": latitude, "custom_longitude": longitude, "custom_lawn_area": round(lawn_area, 1)}
	)
	doc.save(ignore_permissions=True)
	return properties.get_property(address, customer)
