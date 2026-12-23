"""The minimum for a visit as dated Item Prices, so a price increase and the price history cover it (spec 070 Phase 6)."""

import frappe

from portal.services import area_rates, offer_catalogue

GROUP, UNIT = "Rate Card Rules", "Visit"
NAMES = {"Weekly": "Minimum for a weekly visit", "Fortnightly": "Minimum for a biweekly visit"}


def seed() -> None:
	"""Safe to run twice. The first price is the one in the settings; an Item that has a price is never touched."""
	offer_catalogue.make_uom(UNIT)
	offer_catalogue.make_item_group(GROUP)
	for frequency, item in area_rates.MINIMUM_ITEMS.items():
		minimum = area_rates.get_minimum_visit(frequency)
		offer_catalogue.make_item(
			item, NAMES[frequency], UNIT, GROUP, "A rule of the rate card. It is never sold."
		)
		frappe.db.set_value("Item", item, "is_sales_item", 0, update_modified=False)
		if minimum > 0:
			offer_catalogue.make_item_price(item, minimum)
