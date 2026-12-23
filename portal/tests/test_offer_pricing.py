"""Sliced rates and the package prices (spec 025, Phase 1). The rates are the business notes' rates."""

from typing import ClassVar

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.services import area_rates, offer_catalogue, offer_pricing, pricing

SETTINGS = "Evergro Portal Settings"


def use_notes_rates() -> None:
	"""The business notes' rates as the only Item Prices of the slice items, valid for ever."""
	settings = frappe.get_doc(SETTINGS)
	settings.set("area_rates", [])
	settings.save(ignore_permissions=True)
	offer_catalogue.seed()
	for item, _measure, _from_area, _to_area, rate, _is_flat in offer_catalogue.RATES:
		frappe.db.delete("Item Price", {"item_code": item, "price_list": area_rates.PRICE_LIST})
		offer_catalogue.make_item_price(item, rate)
	# The minimum is read from the settings while its Items have no price
	frappe.db.delete("Item Price", {"item_code": ["in", list(area_rates.MINIMUM_ITEMS.values())]})
	settings = frappe.get_doc(SETTINGS)
	settings.fortnightly_uplift_percent = 0
	settings.weekly_minimum_per_visit = settings.fortnightly_minimum_per_visit = 250
	settings.standard_price_position_percent = 70
	settings.save(ignore_permissions=True)


def get_package(areas: dict, package: str, frequency: str = "Weekly") -> dict:
	return next(row for row in offer_pricing.get_packages(areas, frequency) if row["id"] == package)


class TestSlices(FrappeTestCase):
	def setUp(self):
		use_notes_rates()
		self.lawn = [
			row
			for row in area_rates.get_rate_rows()
			if row["measure"] == "Lawn" and not row["is_flat_monthly_price"]
		]

	def test_a_700_square_metre_lawn_is_priced_in_slices(self):
		self.assertAlmostEqual(area_rates.get_sliced_amount(self.lawn, 700), 160 + 220 + 40)

	def test_a_lawn_on_a_slice_edge_uses_only_the_slices_below_it(self):
		self.assertAlmostEqual(area_rates.get_sliced_amount(self.lawn, 200), 160)
		self.assertAlmostEqual(area_rates.get_sliced_amount(self.lawn, 600), 160 + 220)

	def test_the_last_slice_has_no_limit(self):
		self.assertAlmostEqual(area_rates.get_sliced_amount(self.lawn, 1500), 160 + 220 + 240 + 90)

	def test_flat_monthly_price_follows_the_size(self):
		rows = [row for row in area_rates.get_rate_rows() if row["is_flat_monthly_price"]]
		self.assertEqual(area_rates.get_flat_monthly_price(rows, 100), 180)
		self.assertEqual(area_rates.get_flat_monthly_price(rows, 200), 330)
		self.assertEqual(area_rates.get_flat_monthly_price(rows, 700), 540)

	def test_an_extra_large_lawn_has_no_flat_price(self):
		rows = [row for row in area_rates.get_rate_rows() if row["is_flat_monthly_price"]]
		self.assertIsNone(area_rates.get_flat_monthly_price(rows, 1200))


class TestPriceList(FrappeTestCase):
	"""The money is the Item Price valid today; staff add a dated Item Price for an increase (spec 025)."""

	def setUp(self):
		use_notes_rates()

	def add_price(self, item: str, rate: float, **dates):
		frappe.get_doc(
			{
				"doctype": "Item Price",
				"item_code": item,
				"price_list": area_rates.PRICE_LIST,
				"price_list_rate": rate,
				"currency": "ZAR",
				"selling": 1,
				**dates,
			}
		).insert(ignore_permissions=True)

	def test_the_rate_is_the_item_price_valid_today(self):
		self.assertEqual(pricing.get_selling_rate("SVC-LAWN-SM"), 0.8)
		frappe.db.set_value(
			"Item Price",
			{"item_code": "SVC-LAWN-SM", "price_list": area_rates.PRICE_LIST},
			{"valid_from": add_days(nowdate(), -100), "valid_upto": add_days(nowdate(), 29)},
		)
		self.add_price("SVC-LAWN-SM", 0.9, valid_from=add_days(nowdate(), 30))
		self.assertEqual(pricing.get_selling_rate("SVC-LAWN-SM"), 0.8)
		self.assertEqual(pricing.get_selling_rate("SVC-LAWN-SM", add_days(nowdate(), 31)), 0.9)

	def test_a_dated_increase_changes_the_price_on_its_day(self):
		"""The old price ends the day before and the new one starts on the day, which is how staff enter 1 March."""
		frappe.db.set_value(
			"Item Price",
			{"item_code": "SVC-LAWN-SM", "price_list": area_rates.PRICE_LIST},
			{"valid_from": add_days(nowdate(), -100), "valid_upto": add_days(nowdate(), -1)},
		)
		self.add_price("SVC-LAWN-SM", 1.0, valid_from=nowdate())
		self.assertEqual(pricing.get_selling_rate("SVC-LAWN-SM"), 1.0)
		self.assertEqual(pricing.get_selling_rate("SVC-LAWN-SM", add_days(nowdate(), -5)), 0.8)
		rows = [
			row
			for row in area_rates.get_rate_rows()
			if row["measure"] == "Lawn" and not row["is_flat_monthly_price"]
		]
		self.assertAlmostEqual(area_rates.get_sliced_amount(rows, 200), 200.0)

	def test_a_slice_with_no_price_makes_the_package_a_quote(self):
		frappe.db.delete("Item Price", {"item_code": "SVC-LAWN-MED", "price_list": area_rates.PRICE_LIST})
		package = get_package({"Lawn": 700, "Paving": 150}, "PKG-ESSENTIAL")
		self.assertTrue(package["isQuote"])

	def test_the_plan_has_one_line_for_each_slice_with_its_square_metres(self):
		lines = get_package({"Lawn": 700, "Paving": 150, "Garden beds": 80}, "PKG-STANDARD")["lines"]
		lawn = [line for line in lines if line["measure"] == "Lawn"]
		self.assertEqual(
			[(line["item"], line["quantity"]) for line in lawn],
			[("SVC-LAWN-SM", 200), ("SVC-LAWN-MED", 400), ("SVC-LAWN-LG", 100)],
		)
		self.assertEqual([line["amount"] for line in lawn], [160, 220, 40])
		# Standard bills Essential's lines and a top-up, not a bed slice (spec 060)
		self.assertEqual({line["item"] for line in lines} - {line["item"] for line in lawn}, {"SVC-PAVE"})

	def test_the_move_never_overwrites_an_item_price_staff_changed(self):
		frappe.db.set_value(
			"Item Price",
			{"item_code": "SVC-PAVE", "price_list": area_rates.PRICE_LIST},
			"price_list_rate",
			0.2,
		)
		offer_catalogue.seed_item_prices()
		offer_catalogue.seed_item_prices()
		self.assertEqual(pricing.get_selling_rate("SVC-PAVE"), 0.2)
		self.assertEqual(
			frappe.db.count("Item Price", {"item_code": "SVC-PAVE", "price_list": area_rates.PRICE_LIST}), 1
		)

	def test_old_table_rates_become_item_prices_once(self):
		if not frappe.db.has_column("Area Rate Slice", "rate"):
			self.skipTest("a fresh site never had the column")
		frappe.db.delete("Item Price", {"item_code": "SVC-BEDS", "price_list": area_rates.PRICE_LIST})
		frappe.db.sql("update `tabArea Rate Slice` set rate = 0.77 where item = 'SVC-BEDS'")
		offer_catalogue.move_table_rates_to_item_prices()
		offer_catalogue.seed_item_prices()
		self.assertEqual(pricing.get_selling_rate("SVC-BEDS"), 0.77)
		frappe.db.sql("update `tabArea Rate Slice` set rate = 0.99 where item = 'SVC-BEDS'")
		offer_catalogue.move_table_rates_to_item_prices()
		self.assertEqual(pricing.get_selling_rate("SVC-BEDS"), 0.77)


class TestPackages(FrappeTestCase):
	areas: ClassVar[dict] = {"Lawn": 700, "Paving": 150, "Garden beds": 80}

	def setUp(self):
		use_notes_rates()

	def test_the_worked_example_in_the_spec(self):
		self.assertEqual(get_package(self.areas, "PKG-ESSENTIAL")["perVisit"], 435.00)
		self.assertEqual(get_package(self.areas, "PKG-ESSENTIAL")["perMonth"], 1740.00)
		# Essential plus 70% of the gap up to Premium (spec 060): R1,740 + 0.70 x R716
		self.assertEqual(get_package(self.areas, "PKG-STANDARD")["perVisit"], 560.30)
		self.assertEqual(get_package(self.areas, "PKG-STANDARD")["perMonth"], 2241.20)
		self.assertEqual(get_package(self.areas, "PKG-PREMIUM")["perMonth"], 2456.00)

	def test_packages_come_in_order(self):
		ids = [row["id"] for row in offer_pricing.get_packages(self.areas, "Weekly")]
		self.assertEqual(ids, ["PKG-ESSENTIAL", "PKG-STANDARD", "PKG-PREMIUM"])

	def test_the_minimum_call_out_wins_for_a_small_lawn(self):
		package = get_package({"Lawn": 100}, "PKG-ESSENTIAL")
		self.assertEqual(package["perVisit"], 250)
		self.assertEqual(package["perMonth"], 1000)

	def test_fortnightly_has_two_visits_and_the_uplift(self):
		frappe.db.set_single_value(SETTINGS, "fortnightly_uplift_percent", 10)
		package = get_package(self.areas, "PKG-ESSENTIAL", "Fortnightly")
		self.assertEqual(package["perVisit"], 478.50)
		self.assertEqual(package["perMonth"], 957.00)

	def test_premium_is_a_quote_for_an_extra_large_lawn(self):
		package = get_package({"Lawn": 1500, "Paving": 100}, "PKG-PREMIUM")
		self.assertTrue(package["isQuote"])
		self.assertIsNone(package["perMonth"])
		self.assertFalse(get_package({"Lawn": 1500, "Paving": 100}, "PKG-ESSENTIAL")["isQuote"])

	def test_no_lawn_is_a_quote(self):
		self.assertTrue(get_package({}, "PKG-ESSENTIAL")["isQuote"])

	def test_an_empty_rate_table_prices_nothing(self):
		settings = frappe.get_doc(SETTINGS)
		settings.set("area_rates", [])
		settings.save(ignore_permissions=True)
		self.assertTrue(get_package(self.areas, "PKG-ESSENTIAL")["isQuote"])

	def test_premium_has_only_the_two_owner_benefits(self):
		includes = get_package(self.areas, "PKG-PREMIUM")["includes"]
		self.assertIn("50% off the fee of your birthday month, after 6 months with us", includes)
		self.assertIn(
			"Free labour for over-seeding, lawn dressing and mulching when you buy the materials from Evergro",
			includes,
		)
		self.assertFalse(
			[line for line in includes if "winter" in line or "Privilege" in line or "Fifth" in line]
		)
		standard = get_package(self.areas, "PKG-STANDARD")["includes"]
		self.assertFalse([line for line in standard if "birthday" in line])

	def test_the_catalogue_twice_leaves_one_copy(self):
		offer_catalogue.seed()
		offer_catalogue.seed()
		self.assertEqual(frappe.db.count("Item", {"item_code": "SVC-PAVE"}), 1)
		self.assertEqual(frappe.db.count("Product Bundle", {"new_item_code": "PKG-PREMIUM"}), 1)
		self.assertEqual(frappe.db.count("Area Rate Slice", {"parent": SETTINGS, "item": "SVC-PAVE"}), 1)

	def test_add_ons_carry_the_production_monthly_prices(self):
		add_ons = {row["id"]: row for row in offer_pricing.get_add_ons()}
		self.assertEqual(add_ons["SRV-POOL-SKIM-ADDON"]["perMonth"], 250)
		# Hedge trim and weed control are in no offer any more (spec 060)
		self.assertNotIn("SVC-EDGE", add_ons)
		self.assertNotIn("SRV-PAVE-WEED-ADDON", add_ons)


class TestBundleSeed(FrappeTestCase):
	def test_a_missing_bundle_is_made_with_its_items(self):
		"""On a site without the bundle (a fresh install, production) the seed made it empty and failed."""
		code = "PKG-ESSENTIAL"
		children = [row.item_code for row in frappe.get_doc("Product Bundle", code).items]
		frappe.delete_doc("Product Bundle", code, force=True)
		offer_catalogue.make_bundle(code, children)
		made = frappe.get_doc("Product Bundle", code)
		self.assertEqual([row.item_code for row in made.items], children)
