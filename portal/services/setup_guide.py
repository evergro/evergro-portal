"""The staff setup guide on the Evergro workspace (spec 031): Frappe's Module Onboarding, whose steps tick from real data.

Frappe ticks a step only when it is done through the guide. Here each step's check, one small function below, is the
only thing that decides it: `refresh` runs every check after a migrate, daily and when a watched record changes, and
`update_onboarding_step` answers the guide's own "mark complete" with the check instead of the click."""

import json

import frappe
from frappe.desk import desktop
from frappe.utils import flt

from portal.services import area_rates, customer_defaults, offers, pricing

ONBOARDING = "Evergro setup"
COMPANY_WHATSAPP = "custom_whatsapp"
COMPANY_TARGET_RATE = "custom_default_target_hourly_rate"
SETTINGS = "Evergro Portal Settings"
PACKAGES_GROUP = "Offer Packages"
ADD_ONS_GROUP = "Offer Add-ons"
PACKAGE_COUNT = 3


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


def has_area_prices() -> bool:
	"""Every slice item in the settings' Rates by size has a Standard Selling price valid today."""
	rows = area_rates.get_rate_rows()
	return bool(rows) and all(row["rate"] is not None for row in rows)


def has_area_limits() -> bool:
	has_rows = frappe.db.exists("Area Rate Slice", {"parent": SETTINGS, "parenttype": SETTINGS})
	return bool(has_rows) and flt(frappe.db.get_single_value(SETTINGS, "weekly_minimum_per_visit")) > 0


def has_packages() -> bool:
	parents = frappe.get_all("Product Bundle", {"disabled": 0}, pluck="new_item_code")
	in_group = frappe.db.count("Item", {"name": ["in", parents or [""]], "item_group": PACKAGES_GROUP})
	return in_group >= PACKAGE_COUNT


def has_add_on_prices() -> bool:
	"""Every enabled add-on has a price in its stock unit (the one reader, spec 028)."""
	add_ons = frappe.get_all("Item", {"item_group": ADD_ONS_GROUP, "disabled": 0}, pluck="name")
	return bool(add_ons) and all(pricing.get_selling_rate(item) is not None for item in add_ons)


def has_offer_questions() -> bool:
	"""A running Campaign for new clients with at least one question."""
	campaigns = frappe.get_all(
		"Campaign",
		{"custom_audience": "New clients"},
		["name", "custom_start_date", "custom_end_date"],
	)
	return any(
		offers.is_running(campaign)
		and frappe.db.exists("Campaign Question", {"parent": campaign.name, "parenttype": "Campaign"})
		for campaign in campaigns
	)


def has_follow_up_settings() -> bool:
	agent, group = (
		frappe.db.get_single_value(SETTINGS, "quote_follow_up_agent"),
		frappe.db.get_single_value(SETTINGS, "referral_item_group"),
	)
	return bool(agent and group)


def has_crews_and_target_rate() -> bool:
	"""Every active zone has a crew, and the Company a target rate, so visits can be budgeted (spec 006)."""
	crews = frappe.get_all("Route Zone", {"is_active": 1}, pluck="crew")
	company = get_default_company()
	rate = flt(frappe.db.get_value("Company", company, COMPANY_TARGET_RATE)) if company else 0
	return bool(crews) and all(crews) and rate > 0


def has_invited_customer() -> bool:
	return bool(frappe.db.exists("Portal User", {"parenttype": "Customer"}))


CHECKS = {
	"Draw your Route Zones": has_route_zone,
	"Check the map key": has_map_key,
	"Add the company phone and WhatsApp": has_company_contacts,
	"Set the area prices": has_area_prices,
	"Check the area rate limits and minimums": has_area_limits,
	"Check the packages": has_packages,
	"Price the add-ons": has_add_on_prices,
	"Write your offer questions": has_offer_questions,
	"Choose who follows up": has_follow_up_settings,
	"Set the crew and the target rate": has_crews_and_target_rate,
	"Set customer defaults": customer_defaults.has_customer_defaults,
	"Invite your customers": has_invited_customer,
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
