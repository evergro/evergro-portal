from frappe.utils.fixtures import sync_fixtures

from portal.services import offer_catalogue


def execute():
	"""Slice rates move from the settings table to Item Prices in Standard Selling (spec 025). Safe to run twice: an Item
	Price that exists, changed by staff or dated, is never overwritten."""
	sync_fixtures("portal")
	offer_catalogue.make_price_list()
	offer_catalogue.move_table_rates_to_item_prices()
	offer_catalogue.seed_item_prices()
