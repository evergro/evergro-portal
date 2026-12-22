"""The clean-up and the pavement weed control add-on, priced for the drawn property (spec 045 Phases 2 and 3)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import (
	area_rates,
	offer_catalogue,
	offer_pricing,
	offer_subscription,
	pricing,
	property_quotation,
)
from portal.tests.test_offer_pricing import get_package, use_notes_rates
from portal.tests.test_property_quotation import set_drawing
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address

SETTINGS = "Evergro Portal Settings"
WEED = "SRV-PAVE-WEED-ADDON"
CLEAN_UP = "SRV-CLEANUP"
AREAS = {"Lawn": 700, "Paving": 150, "Garden beds": 80}


def set_price(item: str, rate: float, uom: str) -> None:
	if uom == pricing.SQUARE_METRE:
		offer_catalogue.add_square_metre_unit(item)
	frappe.db.delete("Item Price", {"item_code": item, "price_list": pricing.PRICE_LIST})
	frappe.get_doc(
		{
			"doctype": "Item Price",
			"item_code": item,
			"price_list": pricing.PRICE_LIST,
			"price_list_rate": rate,
			"uom": uom,
			"currency": "ZAR",
		}
	).insert(ignore_permissions=True)


def get_add_on(item: str, areas: dict | None = AREAS) -> dict:
	if item in offer_catalogue.RETIRED_ADD_ONS:
		# No longer offered (spec 060), but the way it is priced still reads existing plans' rate per m²
		row = frappe.db.get_value("Item", item, ["name", "item_name", "description"], as_dict=True)
		return offer_pricing.get_add_on(row, area_rates.get_rate_rows(), areas)
	return next(row for row in offer_pricing.get_add_ons(areas) if row["id"] == item)


class TestCleanUpPrice(FrappeTestCase):
	def setUp(self):
		use_notes_rates()
		set_price(CLEAN_UP, 650, "Nos")
		frappe.db.set_single_value(SETTINGS, "clean_up_percent_of_premium", 75)

	def test_it_is_three_quarters_of_the_weekly_premium_month_once(self):
		premium = get_package(AREAS, "PKG-PREMIUM")["perMonth"]
		clean_up = get_add_on(CLEAN_UP)
		self.assertEqual((clean_up["onceOff"], clean_up["perMonth"]), (round(premium * 0.75), None))

	def test_it_reads_the_weekly_premium_when_fortnightly_was_chosen(self):
		weekly = get_package(AREAS, "PKG-PREMIUM", "Weekly")["perMonth"]
		self.assertNotEqual(weekly, get_package(AREAS, "PKG-PREMIUM", "Fortnightly")["perMonth"])
		self.assertEqual(get_add_on(CLEAN_UP)["onceOff"], round(weekly * 0.75))

	def test_the_share_is_a_setting(self):
		frappe.db.set_single_value(SETTINGS, "clean_up_percent_of_premium", 50)
		premium = get_package(AREAS, "PKG-PREMIUM")["perMonth"]
		self.assertEqual(get_add_on(CLEAN_UP)["onceOff"], round(premium * 0.5))

	def test_no_share_or_no_drawing_keeps_the_item_price(self):
		self.assertEqual(get_add_on(CLEAN_UP, None)["onceOff"], 650)
		frappe.db.set_single_value(SETTINGS, "clean_up_percent_of_premium", 0)
		self.assertEqual(get_add_on(CLEAN_UP)["onceOff"], 650)

	def test_a_lawn_premium_cannot_price_gets_no_clean_up_price(self):
		self.assertIsNone(get_add_on(CLEAN_UP, {**AREAS, "Lawn": 1500})["onceOff"])

	def test_the_quote_line_has_the_property_price(self):
		customer = make_customer_with_login("clean-up-price@example.com", "Clean Up Price")
		address = make_address(customer, "45 Clean Street", "Other")
		set_drawing(address, 700, 150, 80)
		doc = frappe.get_doc("Address", address)
		lines = property_quotation.get_lines(doc, "PKG-ESSENTIAL", "Fortnightly", [CLEAN_UP])
		line = next(line for line in lines if line["item_code"] == CLEAN_UP)
		self.assertEqual((line["qty"], line["rate"]), (1, get_add_on(CLEAN_UP)["onceOff"]))


class TestWeedControlAddOn(FrappeTestCase):
	def setUp(self):
		use_notes_rates()
		set_price(WEED, 0.58, "Square Meter")

	def test_it_is_the_rate_per_square_metre_times_the_paving_a_month(self):
		weed = get_add_on(WEED)
		self.assertEqual((weed["perMonth"], weed["onceOff"]), (87.0, None))
		self.assertEqual(weed["area"], {"measure": "paving", "squareMetres": 150, "rate": 0.58})

	def test_no_paving_waits_for_the_drawing(self):
		weed = get_add_on(WEED, {**AREAS, "Paving": 0})
		self.assertEqual((weed["perMonth"], weed["missingMeasure"]), (None, "paving"))

	def test_a_quote_cannot_add_the_retired_weed_control(self):
		customer = make_customer_with_login("weed-price@example.com", "Weed Price")
		address = make_address(customer, "46 Weed Street", "Other")
		set_drawing(address, 700, 150.4, 0)
		doc = frappe.get_doc("Address", address)
		# Spec 060: the weed control is in Standard, so a quote no longer takes it as an add-on
		with self.assertRaises(property_quotation.PropertyNotPriced):
			property_quotation.get_lines(doc, "PKG-ESSENTIAL", "Weekly", [WEED])

	def test_the_plan_bills_the_rate_per_square_metre(self):
		offer_subscription.seed_plans()
		filters = {"item": WEED, "billing_interval": "Month", "price_determination": "Based On Price List"}
		if not frappe.db.exists("Subscription Plan", filters):
			# Not seeded any more (spec 060); a plan an existing customer bills is read the same way
			frappe.get_doc(
				{
					"doctype": "Subscription Plan",
					"plan_name": "_Test Weed Per Metre",
					"item": WEED,
					"price_determination": "Based On Price List",
					"price_list": pricing.PRICE_LIST,
					"currency": "ZAR",
					"billing_interval": "Month",
					"billing_interval_count": 1,
					"custom_visits_per_month": 1,
				}
			).insert(ignore_permissions=True)
		plan = frappe.db.get_value("Subscription Plan", filters)
		self.assertTrue(plan)
		self.assertEqual(pricing.get_plan_rate(plan), 0.58)

	def test_a_price_per_month_stays_a_price_a_month(self):
		set_price(WEED, 60, "Month")
		weed = get_add_on(WEED)
		self.assertEqual((weed["perMonth"], weed["area"], weed["missingMeasure"]), (60, None, None))
