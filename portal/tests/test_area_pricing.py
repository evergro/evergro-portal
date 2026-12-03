"""Lawn area bands (spec 019, Phase 1): the lookup, the band on the address and the plan price."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import area_pricing
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_plan, make_service_item


def make_band(label: str, from_area: float, to_area: float, plans: dict | None = None):
	return frappe.get_doc(
		{
			"doctype": "Lawn Area Band",
			"band_label": label,
			"from_area": from_area,
			"to_area": to_area,
			"plans": [{"frequency": frequency, "plan": plan} for frequency, plan in (plans or {}).items()],
		}
	).insert(ignore_permissions=True)


class AreaPricingTestCase(FrappeTestCase):
	def setUp(self):
		# Bands on a shared dev site are staff data, so each test works inside its own rollback
		frappe.db.delete("Lawn Area Band")


class TestBandRules(AreaPricingTestCase):
	def test_a_band_must_end_above_its_start(self):
		with self.assertRaises(frappe.ValidationError):
			make_band("Backwards", 200, 100)

	def test_overlapping_bands_are_refused(self):
		make_band("100 to 150", 100, 150)
		with self.assertRaises(frappe.ValidationError):
			make_band("140 to 200", 140, 200)

	def test_bands_that_touch_are_allowed(self):
		make_band("100 to 150", 100, 150)
		make_band("150 to 200", 150, 200)

	def test_a_gap_between_bands_is_refused_and_named(self):
		make_band("100 to 150", 100, 150)
		with self.assertRaises(frappe.ValidationError) as caught:
			make_band("200 to 300", 200, 300)
		self.assertIn("150", str(caught.exception))
		self.assertIn("200", str(caught.exception))

	def test_a_band_that_fills_the_gap_is_allowed(self):
		make_band("100 to 150", 100, 150)
		make_band("150 to 200", 150, 200)
		make_band("200 to 300", 200, 300)

	def test_bands_below_or_above_the_set_need_no_filler(self):
		make_band("150 to 200", 150, 200)
		make_band("100 to 150", 100, 150)
		make_band("200 to 300", 200, 300)

	def test_changing_a_band_so_it_opens_a_gap_is_refused(self):
		make_band("100 to 150", 100, 150)
		middle = make_band("150 to 200", 150, 200)
		make_band("200 to 300", 200, 300)
		middle.to_area = 180
		with self.assertRaises(frappe.ValidationError):
			middle.save(ignore_permissions=True)

	def test_deleting_a_middle_band_is_refused_and_an_end_band_is_allowed(self):
		first = make_band("100 to 150", 100, 150)
		middle = make_band("150 to 200", 150, 200)
		last = make_band("200 to 300", 200, 300)
		with self.assertRaises(frappe.ValidationError):
			frappe.delete_doc("Lawn Area Band", middle.name, ignore_permissions=True)
		frappe.delete_doc("Lawn Area Band", last.name, ignore_permissions=True)
		frappe.delete_doc("Lawn Area Band", first.name, ignore_permissions=True)

	def test_one_plan_for_each_frequency(self):
		plan = make_plan("Band test plan", make_service_item("Band test item"), 500)
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{
					"doctype": "Lawn Area Band",
					"band_label": "Twice",
					"from_area": 1,
					"to_area": 2,
					"plans": [{"frequency": "Weekly", "plan": plan}, {"frequency": "Weekly", "plan": plan}],
				}
			).insert(ignore_permissions=True)


class TestGetBand(AreaPricingTestCase):
	def test_the_lower_bound_is_inside_and_the_upper_is_outside(self):
		make_band("100 to 150", 100, 150)
		make_band("150 to 200", 150, 200)
		self.assertEqual(area_pricing.get_band(100), "100 to 150")
		self.assertEqual(area_pricing.get_band(149.9), "100 to 150")
		self.assertEqual(area_pricing.get_band(150), "150 to 200")

	def test_no_band_covers_the_area(self):
		make_band("100 to 150", 100, 150)
		self.assertIsNone(area_pricing.get_band(99))
		self.assertIsNone(area_pricing.get_band(200))

	def test_no_area_gives_no_band(self):
		make_band("100 to 150", 100, 150)
		self.assertIsNone(area_pricing.get_band(None))
		self.assertIsNone(area_pricing.get_band(0))


class TestBandPrice(AreaPricingTestCase):
	def setUp(self):
		super().setUp()
		item = make_service_item("Band test item")
		self.weekly = make_plan("Band weekly plan", item, 640)

	def test_a_band_with_no_plan_has_no_price(self):
		make_band("100 to 150", 100, 150)
		self.assertIsNone(area_pricing.get_band_price("100 to 150", "Weekly"))

	def test_the_price_is_the_plan_cost(self):
		make_band("100 to 150", 100, 150, {"Weekly": self.weekly})
		self.assertEqual(area_pricing.get_band_price("100 to 150", "Weekly"), 640)
		self.assertIsNone(area_pricing.get_band_price("100 to 150", "Fortnightly"))

	def test_an_unknown_frequency_is_refused(self):
		make_band("100 to 150", 100, 150)
		with self.assertRaises(frappe.ValidationError):
			area_pricing.get_band_price("100 to 150", "Daily")


class TestAddressBand(AreaPricingTestCase):
	def make_address(self, area: float | None) -> str:
		customer = make_customer_with_login("band-owner@example.com", "Band Owner")
		return (
			frappe.get_doc(
				{
					"doctype": "Address",
					"address_title": "Band house",
					"address_type": "Shipping",
					"address_line1": "1 Test Road",
					"city": "Johannesburg",
					"country": "South Africa",
					"custom_lawn_area": area,
					"links": [{"link_doctype": "Customer", "link_name": customer}],
				}
			)
			.insert(ignore_permissions=True)
			.name
		)

	def test_saving_the_area_sets_the_band(self):
		make_band("100 to 150", 100, 150)
		address = self.make_address(120)
		self.assertEqual(frappe.db.get_value("Address", address, "custom_area_band"), "100 to 150")

	def test_the_band_follows_a_changed_area(self):
		make_band("100 to 150", 100, 150)
		make_band("150 to 200", 150, 200)
		address = frappe.get_doc("Address", self.make_address(120))
		address.custom_lawn_area = 160
		address.save(ignore_permissions=True)
		self.assertEqual(address.custom_area_band, "150 to 200")

	def test_no_area_means_no_band(self):
		make_band("100 to 150", 100, 150)
		self.assertIsNone(frappe.db.get_value("Address", self.make_address(None), "custom_area_band"))


SETTINGS = "Evergro Portal Settings"
RATES = {
	"weekly_rate_per_square_metre": 1.5,
	"weekly_minimum_per_visit": 200,
	"fortnightly_rate_per_square_metre": 2,
	"fortnightly_minimum_per_visit": 250,
	"weed_control_rate_per_square_metre": 0.8,
}


def set_rates(method: str = "Per m²", **rates) -> None:
	frappe.db.set_single_value(SETTINGS, "pricing_method", method)
	for field, value in {**{field: None for field in RATES}, **rates}.items():
		frappe.db.set_single_value(SETTINGS, field, value)


class TestPricePerSquareMetre(AreaPricingTestCase):
	def test_the_rate_times_the_grass_is_the_price_of_a_visit(self):
		set_rates(**RATES)
		price = area_pricing.get_area_price(300, 0)
		self.assertEqual(price["method"], "Per m²")
		self.assertEqual(
			price["plans"],
			[
				{"frequency": "Weekly", "visitsPerMonth": 4, "perVisit": 450, "perMonth": 1800},
				{"frequency": "Fortnightly", "visitsPerMonth": 2, "perVisit": 600, "perMonth": 1200},
			],
		)

	def test_the_minimum_wins_for_a_small_lawn(self):
		set_rates(**RATES)
		weekly = area_pricing.get_area_price(50, 0)["plans"][0]
		self.assertEqual((weekly["perVisit"], weekly["perMonth"]), (200, 800))

	def test_a_frequency_without_a_rate_is_not_offered(self):
		set_rates(weekly_rate_per_square_metre=1.5, weekly_minimum_per_visit=200)
		self.assertEqual(
			[plan["frequency"] for plan in area_pricing.get_area_price(300, 0)["plans"]], ["Weekly"]
		)

	def test_no_rates_or_no_grass_means_a_quote_by_hand(self):
		set_rates()
		self.assertEqual(area_pricing.get_area_price(300, 40)["plans"], [])
		self.assertIsNone(area_pricing.get_area_price(300, 40)["weedControl"])
		set_rates(**RATES)
		self.assertEqual(area_pricing.get_area_price(0, 40)["plans"], [])

	def test_weed_control_is_priced_on_the_paving(self):
		set_rates(**RATES)
		self.assertEqual(area_pricing.get_area_price(300, 50)["weedControl"], 40)
		self.assertIsNone(area_pricing.get_area_price(300, 0)["weedControl"])


class TestPriceByBand(AreaPricingTestCase):
	def test_bands_price_from_the_plan_cost(self):
		set_rates("Bands", **RATES)
		plan = make_plan("Band weekly plan", make_service_item("Band test item"), 640)
		make_band("100 to 150", 100, 150, {"Weekly": plan})
		price = area_pricing.get_area_price(120, 0)
		self.assertEqual(price["method"], "Bands")
		self.assertEqual(
			price["plans"], [{"frequency": "Weekly", "visitsPerMonth": 4, "perVisit": 160, "perMonth": 640}]
		)

	def test_no_band_means_a_quote_by_hand(self):
		set_rates("Bands")
		self.assertEqual(area_pricing.get_area_price(120, 0)["plans"], [])

	def test_is_band_pricing_follows_the_setting(self):
		set_rates("Bands")
		self.assertTrue(area_pricing.is_band_pricing())
		set_rates("Per m²")
		self.assertFalse(area_pricing.is_band_pricing())


class TestPricingMethodDefault(AreaPricingTestCase):
	def test_saved_settings_get_sliced_per_square_metre_and_a_chosen_method_stays(self):
		from portal.patches.fill_portal_settings_defaults import execute

		frappe.db.set_single_value(SETTINGS, "max_lawn_area", 5000)
		frappe.db.delete("Singles", {"doctype": SETTINGS, "field": "pricing_method"})
		execute()
		execute()
		self.assertEqual(frappe.db.get_single_value(SETTINGS, "pricing_method"), "Sliced per m²")
		frappe.db.set_single_value(SETTINGS, "pricing_method", "Bands")
		execute()
		self.assertEqual(frappe.db.get_single_value(SETTINGS, "pricing_method"), "Bands")


class TestSlicedPlans(AreaPricingTestCase):
	def test_the_lawn_alone_is_priced_in_slices_with_the_minimum(self):
		from portal.tests.test_offer_pricing import use_notes_rates

		use_notes_rates()
		frappe.db.set_single_value(SETTINGS, "pricing_method", "Sliced per m²")
		weekly = area_pricing.get_area_price(700, 0)["plans"][0]
		self.assertEqual((weekly["perVisit"], weekly["perMonth"]), (420, 1680))
		self.assertEqual(area_pricing.get_area_price(50, 0)["plans"][0]["perVisit"], 250)
