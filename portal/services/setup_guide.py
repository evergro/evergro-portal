"""The staff setup guide on the Evergro workspace (spec 031): Frappe's Module Onboarding, whose steps tick from real data.

Frappe ticks a step only when it is done through the guide. Here each step's check, one small function below, is the
only thing that decides it: `refresh` runs every check after a migrate, daily and when a watched record changes, and
`update_onboarding_step` answers the guide's own "mark complete" with the check instead of the click."""

import json

import frappe
from frappe.desk import desktop

ONBOARDING = "Evergro setup"
COMPANY_WHATSAPP = "custom_whatsapp"


def get_default_company() -> str | None:
	return frappe.defaults.get_global_default("company")


def has_route_zone() -> bool:
	"""An active zone with a weekday and a drawn boundary."""
	zones = frappe.get_all("Route Zone", {"is_active": 1, "weekday": ["is", "set"]}, ["boundary"])
	return any(has_boundary(zone.boundary) for zone in zones)


def has_boundary(boundary) -> bool:
	try:
		points = json.loads(boundary) if isinstance(boundary, str) else boundary
	except ValueError:
		return False
	return isinstance(points, list) and len(points) >= 3


def has_map_key() -> bool:
	"""Only whether a key is set; the key itself never leaves the site config."""
	return bool(frappe.conf.get("google_maps_api_key"))


def has_company_contacts() -> bool:
	company = get_default_company()
	if not company:
		return False
	phone, whatsapp = frappe.db.get_value("Company", company, ["phone_no", COMPANY_WHATSAPP]) or (None, None)
	return bool(phone and whatsapp)


CHECKS = {
	"Draw your Route Zones": has_route_zone,
	"Check the map key": has_map_key,
	"Add the company phone and WhatsApp": has_company_contacts,
}


def get_step_states() -> dict[str, bool]:
	return {step: bool(check()) for step, check in CHECKS.items()}


def refresh(doc=None, method=None) -> None:
	"""Ticks and clears every step from the data, and the guide as a whole: it is complete only when every step is.
	Also a doc event, so it takes and ignores the document."""
	if not frappe.db.exists("Module Onboarding", ONBOARDING):
		return
	states = get_step_states()
	for step, is_done in states.items():
		if frappe.db.exists("Onboarding Step", step):
			set_if_changed("Onboarding Step", step, is_done)
	set_if_changed("Module Onboarding", ONBOARDING, all(states.values()))


def set_if_changed(doctype: str, name: str, is_done: bool) -> None:
	if bool(frappe.db.get_value(doctype, name, "is_complete")) != is_done:
		frappe.db.set_value(doctype, name, "is_complete", int(is_done), update_modified=False)


@frappe.whitelist()
def update_onboarding_step(name: str | int, field: str, value: int | str):
	"""Overrides Frappe's method behind the guide's buttons. Skipping works as usual; a step of ours is complete only
	when its check passes, whatever the click said. Other apps' steps are left to Frappe."""
	if name in CHECKS and field == "is_complete":
		set_if_changed("Onboarding Step", name, bool(CHECKS[name]()))
		return
	return desktop.update_onboarding_step(name, field, value)
