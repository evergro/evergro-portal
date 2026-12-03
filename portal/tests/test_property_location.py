"""The pin and the grass and paving shapes on a property (spec 019, phases 2 and 4)."""

import json

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import portal as portal_api
from portal.services import lawn_shapes, property_location
from portal.tests.test_area_pricing import make_band
from portal.tests.utils import get_type_keys, make_customer_with_login
from portal.tests.visit_utils import make_address


# About 12 m by 10 m (120 m²) of grass and 5 m by 4 m (20 m²) of paving near the pin
def rectangle(lat: float, lng: float, metres_north: float, metres_east: float) -> list[dict]:
	north, east = metres_north / 111320, metres_east / 99960
	return [
		{"lat": lat, "lng": lng},
		{"lat": lat + north, "lng": lng},
		{"lat": lat + north, "lng": lng + east},
		{"lat": lat, "lng": lng + east},
	]


GRASS = {"type": "grass", "path": rectangle(-26.1076, 28.0567, 12, 10)}
PAVING = {"type": "paving", "path": rectangle(-26.1078, 28.0567, 5, 4)}
PIN = {"latitude": -26.1076, "longitude": 28.0567, "shapes": [GRASS, PAVING]}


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

	def stored(self, field: str):
		return frappe.db.get_value("Address", self.address, field)

	def test_the_server_works_out_grass_and_paving_from_the_shapes(self):
		saved = self.call()
		self.assertAlmostEqual(saved["lawnArea"], 120, delta=1)
		self.assertAlmostEqual(saved["pavingArea"], 20, delta=0.5)
		self.assertEqual(saved["lawnShapes"], [GRASS, PAVING])
		self.assertEqual(json.loads(self.stored("custom_lawn_shapes")), [GRASS, PAVING])

	def test_several_grass_shapes_add_up(self):
		back = {"type": "grass", "path": rectangle(-26.1080, 28.0567, 10, 10)}
		saved = self.call(shapes=[GRASS, back])
		self.assertAlmostEqual(saved["lawnArea"], 220, delta=2)
		self.assertIsNone(saved["pavingArea"])

	def test_the_area_matches_googles_formula(self):
		# A 0.0001° square at the equator is R² x Δlng x (sin lat2 - sin lat1) = 123.92 m² (R = 6378137), as Google's computeArea gives
		square = [
			{"lat": 0, "lng": 0},
			{"lat": 0.0001, "lng": 0},
			{"lat": 0.0001, "lng": 0.0001},
			{"lat": 0, "lng": 0.0001},
		]
		self.assertAlmostEqual(lawn_shapes.get_path_area(square), 123.92, delta=0.01)

	def test_the_owner_saves_and_the_band_follows_the_grass(self):
		make_band("100 to 150", 100, 150)
		saved = self.call()
		self.assertEqual(saved["latitude"], PIN["latitude"])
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
		self.assertIsNone(self.stored("custom_lawn_area") or None)

	def test_bad_shapes_are_refused_and_nothing_is_saved(self):
		for shapes in (
			[],
			[{"type": "grass", "path": GRASS["path"][:2]}],
			[{"type": "roof", "path": GRASS["path"]}],
			[{"type": "grass", "path": [{"lat": 99, "lng": 1}] * 3}],
			[{"type": "grass", "path": [{"x": 1}] * 3}],
			"nonsense",
		):
			with self.subTest(shapes=shapes), self.assertRaises((lawn_shapes.InvalidShapes, ValueError)):
				self.call(shapes=shapes)
		self.assertIsNone(self.stored("custom_lawn_shapes"))

	def test_a_verified_measurement_is_refused_and_kept(self):
		self.call()
		frappe.db.set_value("Address", self.address, "custom_lawn_verified", 1)
		with self.assertRaises(frappe.PermissionError):
			self.call(shapes=[PAVING])
		self.assertEqual(json.loads(self.stored("custom_lawn_shapes")), [GRASS, PAVING])
		self.assertEqual(self.stored("custom_lawn_verified"), 1)

	def test_staff_cannot_change_a_verified_measurement_in_desk_either(self):
		self.call()
		frappe.db.set_value("Address", self.address, "custom_lawn_verified", 1)
		frappe.set_user("Administrator")
		for field, value in (
			("custom_lawn_shapes", json.dumps([PAVING])),
			("custom_lawn_area", 999),
			("custom_paving_area", 999),
			("custom_beds_area", 999),
		):
			doc = frappe.get_doc("Address", self.address)
			doc.set(field, value)
			with self.subTest(field=field), self.assertRaises(frappe.PermissionError):
				doc.save()
		# Other fields still save, and the measure is untouched
		doc = frappe.get_doc("Address", self.address)
		doc.address_line2 = "Unit 2"
		doc.save()
		self.assertEqual(json.loads(self.stored("custom_lawn_shapes")), [GRASS, PAVING])

	def test_unticking_verified_lets_staff_and_the_customer_edit_and_ticking_locks_again(self):
		self.call()
		frappe.db.set_value("Address", self.address, "custom_lawn_verified", 1)
		frappe.set_user("Administrator")
		doc = frappe.get_doc("Address", self.address)
		doc.custom_lawn_verified = 0
		doc.save()
		doc = frappe.get_doc("Address", self.address)
		doc.custom_lawn_shapes = json.dumps([GRASS])
		doc.save()
		self.assertEqual(json.loads(self.stored("custom_lawn_shapes")), [GRASS])
		self.call(shapes=[GRASS, PAVING])
		self.assertEqual(json.loads(self.stored("custom_lawn_shapes")), [GRASS, PAVING])
		frappe.set_user("Administrator")
		doc = frappe.get_doc("Address", self.address)
		doc.custom_lawn_verified = 1
		doc.save()
		with self.assertRaises(frappe.PermissionError):
			self.call(shapes=[GRASS])
		self.assertEqual(json.loads(self.stored("custom_lawn_shapes")), [GRASS, PAVING])

	def test_the_property_says_when_it_is_verified(self):
		self.assertFalse(self.call()["isLawnVerified"])
		frappe.db.set_value("Address", self.address, "custom_lawn_verified", 1)
		frappe.set_user("pin-mine@example.com")
		self.assertTrue(portal_api.get_property(self.address)["isLawnVerified"])

	def test_a_staff_save_in_desk_keeps_it_verified_and_recomputes_the_areas(self):
		self.call()
		frappe.set_user("Administrator")
		doc = frappe.get_doc("Address", self.address)
		doc.custom_lawn_verified = 1
		doc.custom_lawn_shapes = json.dumps([GRASS])
		doc.custom_paving_area = 999
		doc.save()
		self.assertEqual(self.stored("custom_lawn_verified"), 1)
		self.assertEqual(self.stored("custom_paving_area"), 0)
		self.assertAlmostEqual(self.stored("custom_lawn_area"), 120, delta=1)

	def test_staff_may_type_the_area_when_nothing_is_drawn(self):
		doc = frappe.get_doc("Address", self.address)
		doc.custom_lawn_area = 300
		doc.save()
		self.assertEqual(self.stored("custom_lawn_area"), 300)

	def test_only_staff_get_the_desk_map_key(self):
		frappe.set_user("pin-mine@example.com")
		with self.assertRaises(frappe.PermissionError):
			portal_api.get_desk_map_key()

	def test_more_than_the_limit_is_refused(self):
		frappe.db.set_single_value("Evergro Portal Settings", "max_lawn_area", 100)
		with self.assertRaises(lawn_shapes.InvalidShapes):
			self.call()
		self.assertIsNone(self.stored("custom_lawn_shapes"))


class TestMoveLawnOutline(FrappeTestCase):
	def test_an_outline_becomes_one_grass_shape_and_a_second_run_changes_nothing(self):
		from portal.patches import move_lawn_outline_to_shapes as patch

		row = frappe._dict(name="x", custom_lawn_outline=json.dumps(GRASS["path"]), custom_lawn_shapes=None)
		calls = []
		original = frappe.db.set_value
		frappe.db.set_value = lambda *args, **kwargs: calls.append(args)
		try:
			patch.move_outline(row)
			patch.move_outline(frappe._dict(row, custom_lawn_shapes=json.dumps([PAVING])))
		finally:
			frappe.db.set_value = original
		self.assertEqual(len(calls), 1)
		self.assertEqual(json.loads(calls[0][3]), [GRASS])

	def test_the_patch_runs_twice_without_the_old_field(self):
		from portal.patches import move_lawn_outline_to_shapes as patch

		patch.execute()
		patch.execute()
		self.assertFalse(frappe.db.exists("Custom Field", "Address-custom_lawn_outline"))
		self.assertTrue(frappe.db.exists("Custom Field", "Address-custom_lawn_shapes"))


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
