"""What a plan's package costs on the rate card, next to what the customer pays (spec 070 Phases 4 to 6)."""

import frappe

from portal.services import (
	offer_pricing,
	package_options,
	package_parts,
	package_price,
	plan_change,
	properties,
	property_quotation,
)


def get_running_plans() -> list:
	"""Every running customer plan, by customer."""
	names = frappe.get_all(
		"Subscription",
		filters={"party_type": "Customer", "status": ["in", properties.RUNNING_STATUSES]},
		pluck="name",
		order_by="party asc, name asc",
	)
	return [frappe.get_doc("Subscription", name) for name in names]


def get_sold_item(subscription) -> str | None:
	"""The Item of the plan's one package row, or None for a plan of another shape."""
	row = plan_change.get_package_row(subscription)
	item = plan_change.get_row_item(row) if row else None
	return item if item and package_options.is_sold_item(item) else None


def get_price(subscription, item: str) -> dict | None:
	return package_price.find(
		item,
		subscription.party,
		subscription.get("custom_service_address"),
		package_price.get_reading_date(subscription),
	)


def get_package(address: str | None, item: str, card: dict | None = None) -> dict | None:
	"""The sold Item priced on the property's checked drawing, from today's card or the one given. None when the card
	has no price for it: no drawing, a business package or a lawn quoted by hand."""
	frequency = package_options.get_frequency(item)
	if not address or not frequency or package_options.is_hand_priced(item):
		return None
	doc = frappe.get_doc("Address", address)
	if not doc.custom_lawn_verified or not doc.custom_lawn_area:
		return None
	packages = offer_pricing.get_packages(property_quotation.get_areas(doc), frequency, card)
	definition = package_options.get_definition(item)
	package = next((row for row in packages if row["id"] == definition), None)
	return package if package and not package["isQuote"] else None


def get_rate(address: str | None, item: str, card: dict | None = None) -> float | None:
	package = get_package(address, item, card)
	return package_parts.get_parts(package)["rate"] if package else None
