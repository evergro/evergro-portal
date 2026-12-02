"""Route zones (spec 021): the point in the polygon, the Address's zone and the next zone-day with room."""

import json

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate

from portal.services import route_zones
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_visit

# A 0.01° square (about 1 km) south of Johannesburg, and an L shape that leaves its north-east corner out
SQUARE = [
	{"lat": -26.20, "lng": 28.00},
	{"lat": -26.20, "lng": 28.01},
	{"lat": -26.21, "lng": 28.01},
	{"lat": -26.21, "lng": 28.00},
]
L_SHAPE = [
	{"lat": -26.30, "lng": 28.00},
	{"lat": -26.30, "lng": 28.01},
	{"lat": -26.305, "lng": 28.01},
	{"lat": -26.305, "lng": 28.005},
	{"lat": -26.31, "lng": 28.005},
	{"lat": -26.31, "lng": 28.00},
]


def make_zone(name: str, boundary: list | None = None, weekday: str = "Tuesday", **values) -> str:
	return (
		frappe.get_doc(
			{
				"doctype": "Route Zone",
				"zone_name": name,
				"weekday": weekday,
				"boundary": json.dumps(boundary) if boundary else None,
				**values,
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


class ZoneTestCase(FrappeTestCase):
	def setUp(self):
		# Zones on the shared dev site are staff data; each test works inside its own rollback
		frappe.db.delete("Route Zone")


class TestPointInZone(ZoneTestCase):
	def test_a_point_inside_and_outside_the_square(self):
		make_zone("Square", SQUARE)
		self.assertEqual(route_zones.get_zone_for_point(-26.205, 28.005), "Square")
		self.assertIsNone(route_zones.get_zone_for_point(-26.215, 28.005))

	def test_the_missing_corner_of_an_l_shape_is_outside(self):
		make_zone("L", L_SHAPE)
		self.assertEqual(route_zones.get_zone_for_point(-26.302, 28.008), "L")
		self.assertEqual(route_zones.get_zone_for_point(-26.308, 28.002), "L")
		self.assertIsNone(route_zones.get_zone_for_point(-26.308, 28.008))

	def test_an_inactive_zone_takes_no_point(self):
		make_zone("Square", SQUARE, is_active=0)
		self.assertIsNone(route_zones.get_zone_for_point(-26.205, 28.005))

	def test_a_bad_boundary_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			make_zone("Two points", SQUARE[:2])


class TestAddressZone(ZoneTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("zone-owner@example.com", "Zone Owner")

	def save_pin(self, address: str, latitude: float, longitude: float, zone: str | None = None):
		doc = frappe.get_doc("Address", address)
		doc.update({"custom_latitude": latitude, "custom_longitude": longitude, "custom_route_zone": zone})
		doc.save(ignore_permissions=True)
		return doc.custom_route_zone

	def test_the_pin_fills_the_zone(self):
		make_zone("Square", SQUARE)
		self.assertEqual(self.save_pin(make_address(self.customer), -26.205, 28.005), "Square")

	def test_a_zone_set_by_hand_stays(self):
		make_zone("Square", SQUARE)
		make_zone("Elsewhere", L_SHAPE, weekday="Friday")
		self.assertEqual(
			self.save_pin(make_address(self.customer), -26.205, 28.005, "Elsewhere"), "Elsewhere"
		)

	def test_no_pin_means_no_zone(self):
		make_zone("Square", SQUARE)
		self.assertIsNone(frappe.db.get_value("Address", make_address(self.customer), "custom_route_zone"))


class TestNextOpenDay(ZoneTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("zone-day@example.com", "Zone Day")

	def test_the_next_zone_weekday_after_the_date(self):
		zone = make_zone("Square", SQUARE, weekday="Tuesday")
		self.assertEqual(route_zones.get_next_open_day(zone, getdate("2027-03-01")), getdate("2027-03-02"))
		self.assertEqual(route_zones.get_next_open_day(zone, getdate("2027-03-02")), getdate("2027-03-09"))

	def test_a_full_day_is_skipped(self):
		zone = make_zone("Square", SQUARE, weekday="Tuesday", capacity_per_day=1)
		address = make_address(self.customer)
		frappe.db.set_value("Address", address, "custom_route_zone", zone)
		make_visit(self.customer, address, scheduled_date="2027-03-02")
		self.assertEqual(route_zones.get_next_open_day(zone, getdate("2027-03-01")), getdate("2027-03-09"))

	def test_no_capacity_means_no_limit(self):
		zone = make_zone("Square", SQUARE, weekday="Tuesday")
		address = make_address(self.customer)
		frappe.db.set_value("Address", address, "custom_route_zone", zone)
		make_visit(self.customer, address, scheduled_date="2027-03-02")
		self.assertEqual(
			route_zones.get_next_open_day(zone, add_days("2027-03-02", -1)), getdate("2027-03-02")
		)


class TestZoneOutlines(ZoneTestCase):
	"""The other zones on the zone map in Desk (spec 030)."""

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_only_active_zones_with_a_boundary(self):
		make_zone("Outline active", SQUARE, weekday="Thursday")
		make_zone("Outline inactive", L_SHAPE, is_active=0)
		make_zone("Outline empty")
		outlines = route_zones.get_outlines()
		self.assertEqual([zone["name"] for zone in outlines], ["Outline active"])
		self.assertEqual(outlines[0]["weekday"], "Thursday")
		self.assertEqual(outlines[0]["boundary"], SQUARE)

	def test_a_customer_and_a_guest_are_refused(self):
		make_customer_with_login("outline-customer@example.com", "Outline Customer")
		for user in ("outline-customer@example.com", "Guest"):
			frappe.set_user(user)
			with self.subTest(user=user), self.assertRaises(frappe.PermissionError):
				route_zones.get_outlines()
