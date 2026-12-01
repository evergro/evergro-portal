"""The pin and the lawn on a property (spec 019, Phase 2)."""

import json

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import portal as portal_api
from portal.services import property_location
from portal.tests.test_area_pricing import make_band
from portal.tests.utils import get_type_keys, make_customer_with_login
from portal.tests.visit_utils import make_address

PIN = {"latitude": -26.1076, "longitude": 28.0567, "lawn_area": 120.5}


class TestSetPropertyLocation(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.mine = make_customer_with_login("pin-mine@example.com", "Pin Mine")
		cls.theirs = make_customer_with_login("pin-theirs@example.com", "Pin Theirs")

	def setUp(self):
		frappe.db.delete("Lawn Area Band")
		frappe.db.set_single_value("Evergro Portal Settings", "max_lawn_area", 5000)
		self.address = make_address(self.mine)
		self.theirs_address = make_address(self.theirs)

	def tearDown(self):
		frappe.set_user("Administrator")

	def call(self, address: str | None = None, **values):
		frappe.set_user("pin-mine@example.com")
		return portal_api.set_property_location(address or self.address, **{**PIN, **values})

	def test_the_owner_saves_the_pin_and_the_band_follows(self):
		make_band("100 to 150", 100, 150)
		saved = self.call()
		self.assertEqual(saved["latitude"], PIN["latitude"])
		self.assertEqual(saved["lawnArea"], 120.5)
		self.assertEqual(saved["areaBand"], "100 to 150")

	def test_an_area_no_band_covers_has_no_band(self):
		self.assertIsNone(self.call()["areaBand"])

	def test_the_property_has_the_keys_of_the_type(self):
		self.assertEqual(sorted(self.call()), sorted(get_type_keys("Property")))

	def test_someone_elses_property_looks_missing_and_is_not_changed(self):
		with self.assertRaises(frappe.DoesNotExistError):
			self.call(self.theirs_address)
		self.assertIsNone(frappe.db.get_value("Address", self.theirs_address, "custom_lawn_area") or None)

	def test_a_pin_off_the_map_is_refused_and_nothing_is_saved(self):
		with self.assertRaises(property_location.InvalidLocation):
			self.call(latitude=95)
		self.assertIsNone(frappe.db.get_value("Address", self.address, "custom_lawn_area") or None)

	def test_the_outline_is_stored_returned_and_clears_the_staff_check(self):
		corners = [
			{"lat": -26.1, "lng": 28.0},
			{"lat": -26.1, "lng": 28.001},
			{"lat": -26.101, "lng": 28.001},
		]
		frappe.db.set_value("Address", self.address, "custom_lawn_verified", 1)
		saved = self.call(outline=corners)
		self.assertEqual(saved["lawnOutline"], corners)
		self.assertEqual(
			json.loads(frappe.db.get_value("Address", self.address, "custom_lawn_outline")), corners
		)
		self.assertEqual(frappe.db.get_value("Address", self.address, "custom_lawn_verified"), 0)

	def test_a_bad_outline_is_refused_and_nothing_is_saved(self):
		for outline in ([{"lat": 1, "lng": 1}], [{"lat": 99, "lng": 1}] * 3, [{"x": 1}] * 3, "nonsense"):
			with (
				self.subTest(outline=outline),
				self.assertRaises((property_location.InvalidLocation, ValueError)),
			):
				self.call(outline=outline)
		self.assertIsNone(frappe.db.get_value("Address", self.address, "custom_lawn_area") or None)

	def test_only_staff_get_the_desk_map_key(self):
		frappe.set_user("pin-mine@example.com")
		with self.assertRaises(frappe.PermissionError):
			portal_api.get_desk_map_key()

	def test_a_lawn_over_the_limit_is_refused(self):
		with self.assertRaises(property_location.InvalidLocation):
			self.call(lawn_area=5001)

	def test_no_area_is_refused(self):
		with self.assertRaises(property_location.InvalidLocation):
			self.call(lawn_area=0)

	def test_the_limit_is_a_setting(self):
		frappe.db.set_single_value("Evergro Portal Settings", "max_lawn_area", 100)
		with self.assertRaises(property_location.InvalidLocation):
			self.call(lawn_area=120)


class TestMapConfig(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_the_key_comes_from_the_site_config(self):
		make_customer_with_login("pin-key@example.com", "Pin Key")
		frappe.set_user("pin-key@example.com")
		frappe.conf.google_maps_api_key = "test-key"
		try:
			self.assertEqual(portal_api.get_map_config(), {"apiKey": "test-key"})
		finally:
			del frappe.conf["google_maps_api_key"]

	def test_a_missing_key_fails_loudly(self):
		frappe.conf.pop("google_maps_api_key", None)
		with self.assertRaises(frappe.ValidationError):
			property_location.get_map_config()
