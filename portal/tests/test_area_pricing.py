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
