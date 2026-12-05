"""The Map view of Route Zone in Desk (spec 051 Phase 1)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import portal as portal_api
from portal.services import offer_property
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_route_zones import SQUARE, make_zone
from portal.tests.test_waitlist_report import make_waiting
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_plan, make_service_item, make_subscription

INSIDE = {"lat": -26.205, "lng": 28.005}
ITEM = "Zone Map Lawn"


class TestZoneMap(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.email = "zone-map@example.com"
		cls.customer = make_customer_with_login(cls.email, "Zone Map")
		make_service_item(ITEM, target_rate=200)
		cls.plan = make_plan("Zone map weekly", ITEM, 800, 4)

	def setUp(self):
		use_notes_rates()
		offer_property.make_waitlist_status()
		frappe.db.delete("Route Zone")
		self.zone = make_zone("Map square", SQUARE, weekday="Tuesday")

	def tearDown(self):
		frappe.set_user("Administrator")

	def make_property(self, line, zone, pin=INSIDE):
		address = make_address(self.customer, line=line, address_type="Shipping")
		values = {"custom_route_zone": zone}
		if pin:
			values.update({"custom_latitude": pin["lat"], "custom_longitude": pin["lng"]})
		frappe.db.set_value("Address", address, values)
		return address

	def get_map(self):
		result = portal_api.get_zone_map()
		return result, {row["address"]: row for row in result["properties"]}

	def test_every_customer_pin_shows_with_its_zone_and_running_subscription(self):
		served = self.make_property("1 Served Road", self.zone)
		subscription = make_subscription(self.customer, self.plan, service_address=served)
		frappe.db.set_value("Subscription", subscription, "status", "Active")
		unzoned = self.make_property("2 Lonely Road", None)
		unpinned = self.make_property("3 No Pin Road", self.zone, pin=None)
		_result, rows = self.get_map()
		self.assertEqual((rows[served]["zone"], rows[served]["subscription"]), (self.zone, subscription))
		self.assertEqual((rows[unzoned]["zone"], rows[unzoned]["subscription"]), (None, None))
		self.assertEqual(rows[unzoned]["customer"], self.customer)
		self.assertIn("2 Lonely Road", rows[unzoned]["address_line"])
		self.assertNotIn(unpinned, rows)

	def test_a_waitlisted_lead_shows_and_is_counted_in_the_zone_around_it(self):
		self.make_property("4 Counted Road", self.zone)
		lead = make_waiting("Map Waiting", "8109", INSIDE)
		result, _rows = self.get_map()
		self.assertIn(lead, [row["lead"] for row in result["waiting"]])
		zone = next(zone for zone in result["zones"] if zone["name"] == self.zone)
		self.assertEqual(
			(zone["weekday"], zone["is_active"], len(zone["boundary"])), ("Tuesday", 1, len(SQUARE))
		)
		self.assertGreaterEqual(zone["property_count"], 1)
		self.assertGreaterEqual(zone["waiting_count"], 1)

	def test_an_inactive_zone_is_on_the_map(self):
		make_zone("Map sleeping", SQUARE, weekday="Friday", is_active=0)
		result, _rows = self.get_map()
		self.assertIn("Map sleeping", [zone["name"] for zone in result["zones"]])

	def test_a_customer_is_refused(self):
		frappe.set_user(self.email)
		with self.assertRaises(frappe.PermissionError):
			portal_api.get_zone_map()
