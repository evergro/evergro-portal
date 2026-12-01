"""Sliced rates and the package prices (spec 025, Phase 1). The rates are the business notes' rates."""

from typing import ClassVar

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import area_rates, offer_catalogue, offer_pricing

SETTINGS = "Evergro Portal Settings"


def use_notes_rates() -> None:
	settings = frappe.get_doc(SETTINGS)
	settings.set("area_rates", [])
	settings.save(ignore_permissions=True)
	offer_catalogue.seed()
	settings = frappe.get_doc(SETTINGS)
	settings.fortnightly_uplift_percent = 0
	settings.weekly_minimum_per_visit = settings.fortnightly_minimum_per_visit = 250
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


class TestPackages(FrappeTestCase):
	areas: ClassVar[dict] = {"Lawn": 700, "Paving": 150, "Garden beds": 80}

	def setUp(self):
		use_notes_rates()

	def test_the_worked_example_in_the_spec(self):
		self.assertEqual(get_package(self.areas, "PKG-ESSENTIAL")["perVisit"], 435.00)
		self.assertEqual(get_package(self.areas, "PKG-ESSENTIAL")["perMonth"], 1740.00)
		self.assertEqual(get_package(self.areas, "PKG-STANDARD")["perVisit"], 479.00)
		self.assertEqual(get_package(self.areas, "PKG-STANDARD")["perMonth"], 1916.00)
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
		self.assertIsNone(add_ons["SVC-EDGE"]["perMonth"])
		self.assertEqual(add_ons["SVC-EDGE"]["ratePerSquareMetre"], 1.2)


class TestBundleSeed(FrappeTestCase):
	def test_a_missing_bundle_is_made_with_its_items(self):
		"""On a site without the bundle (a fresh install, production) the seed made it empty and failed."""
		code = "PKG-ESSENTIAL"
		children = [row.item_code for row in frappe.get_doc("Product Bundle", code).items]
		frappe.delete_doc("Product Bundle", code, force=True)
		offer_catalogue.make_bundle(code, children)
		made = frappe.get_doc("Product Bundle", code)
		self.assertEqual([row.item_code for row in made.items], children)
