"""Properties by zone and the pins on the zone map (spec 034 Phases 1 and 2)."""

import frappe
from frappe.desk.query_report import run
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.api import portal as portal_api
from portal.evergro.report.properties_by_zone import properties_by_zone
from portal.tests.test_route_zones import SQUARE, make_zone
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_plan, make_service_item, make_subscription, make_visit

ITEM = "Zone Report Lawn"


class TestPropertiesByZone(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.email = "zone-report@example.com"
		cls.customer = make_customer_with_login(cls.email, "Zone Report")
		make_service_item(ITEM, target_rate=200)
		cls.plan = make_plan("Zone report weekly", ITEM, 800, 4)

	def setUp(self):
		frappe.db.delete("Route Zone")
		self.zone = make_zone(
			f"Report square {frappe.generate_hash(length=5)}", SQUARE, weekday="Tuesday", capacity_per_day=1
		)
		self.pinned = self.make_property("1 Pin Road", self.zone, pin=True)
		self.unpinned = self.make_property("2 No Pin Road", None, pin=False)

	def tearDown(self):
		frappe.set_user("Administrator")

	def make_property(self, line, zone, pin, status="Active"):
		address = make_address(self.customer, line=line, address_type="Shipping")
		values = {"custom_route_zone": zone}
		if pin:
			values.update({"custom_latitude": -26.205, "custom_longitude": 28.005})
		frappe.db.set_value("Address", address, values)
		subscription = make_subscription(self.customer, self.plan, service_address=address)
		frappe.db.set_value("Subscription", subscription, "status", status)
		return {"address": address, "subscription": subscription}

	def run_report(self, **filters):
		_columns, rows, _message, _chart, summary = properties_by_zone.execute(filters)
		return {row["address"]: row for row in rows}, summary

	def test_desk_opens_the_report_for_sales_who_cannot_read_subscriptions(self):
		user = "zone-report-sales@example.com"
		if not frappe.db.exists("User", user):
			frappe.get_doc(
				{
					"doctype": "User",
					"email": user,
					"first_name": "Zone Sales",
					"send_welcome_email": 0,
					"roles": [{"role": "Sales Manager"}, {"role": "Sales User"}],
				}
			).insert(ignore_permissions=True)
		frappe.set_user(user)
		rows = run("Properties by zone", filters={})["result"]
		addresses = [row["address"] for row in rows if isinstance(row, dict)]
		self.assertIn(self.pinned["address"], addresses)

	def test_a_property_without_a_pin_shows_with_the_no_pin_filter(self):
		rows, _summary = self.run_report(no_pin=1)
		self.assertIn(self.unpinned["address"], rows)
		self.assertNotIn(self.pinned["address"], rows)
		rows, _summary = self.run_report(no_zone=1)
		self.assertEqual(rows[self.unpinned["address"]]["zone"], None)

	def test_a_property_in_a_zone_shows_its_weekday_and_next_visit(self):
		visit = make_visit(
			self.customer,
			self.pinned["address"],
			subscription=self.pinned["subscription"],
			scheduled_date=add_days(nowdate(), 3),
			status="Upcoming",
		)
		row = self.run_report(zone=self.zone)[0][self.pinned["address"]]
		self.assertEqual((row["weekday"], row["has_pin"], row["visits_per_month"]), ("Tuesday", 1, 4))
		self.assertEqual(str(row["next_visit"]), str(visit.scheduled_date))

	def test_a_cancelled_subscription_is_left_out(self):
		cancelled = self.make_property("3 Gone Road", self.zone, pin=True, status="Cancelled")
		self.assertNotIn(cancelled["address"], self.run_report()[0])

	def test_it_says_what_each_plan_lacks_before_visits(self):
		rows = self.run_report(not_ready=1)[0]
		self.assertEqual(
			rows[self.unpinned["address"]]["missing"],
			"Map pin, Route zone, Verified drawing, Create service visits ticked",
		)
		frappe.db.set_value("Address", self.pinned["address"], "custom_lawn_verified", 1)
		frappe.db.set_value("Subscription", self.pinned["subscription"], "custom_create_service_visits", 1)
		self.assertNotIn(self.pinned["address"], self.run_report(not_ready=1)[0])
		self.assertEqual(self.run_report()[0][self.pinned["address"]]["missing"], "")

	def test_a_plan_with_no_property_or_a_second_plan_is_listed_too(self):
		loose = make_subscription(self.customer, self.plan)
		second = make_subscription(self.customer, self.plan, service_address=self.pinned["address"])
		_columns, rows, *_rest = properties_by_zone.execute({"not_ready": 1})
		by_plan = {row["subscription"]: row for row in rows}
		self.assertTrue(by_plan[loose]["missing"].startswith("Service Address"))
		self.assertIn(second, by_plan)
		self.assertIn("First payment", self.missing_when_unpaid(loose))

	def missing_when_unpaid(self, subscription):
		frappe.db.set_value("Customer", self.customer, "custom_sign_up_unpaid", 1)
		self.addCleanup(frappe.db.set_value, "Customer", self.customer, "custom_sign_up_unpaid", 0)
		doc = frappe.get_doc("Subscription", subscription)
		doc.run_method("onload")
		return doc.get_onload("missing_for_visits")

	def test_the_footer_counts_each_zone_against_its_capacity(self):
		self.make_property("4 Second Road", self.zone, pin=True)
		_rows, summary = self.run_report()
		row = next(row for row in summary if row["label"].startswith(self.zone))
		self.assertEqual(row["value"], "2 properties, 1 a day")
		self.assertEqual(row["indicator"], "Red")

	def test_the_pins_are_of_one_zone_only(self):
		other = make_zone(
			"Report other", [{"lat": p["lat"] - 1, "lng": p["lng"]} for p in SQUARE], weekday="Friday"
		)
		elsewhere = self.make_property("5 Far Road", other, pin=True)
		frappe.db.set_value("Address", elsewhere["address"], "custom_latitude", -27.205)
		pins = portal_api.get_route_zone_pins(self.zone)
		self.assertEqual(pins["properties"], [{"lat": -26.205, "lng": 28.005}])
		self.assertIsInstance(pins["waiting"], list)

	def test_every_waiting_pin_is_returned_for_a_saved_and_a_new_zone(self):
		from portal.tests.test_waitlist_report import make_waiting

		pin = {"lat": -26.1891349, "lng": 27.9990607}
		lead = make_waiting("Pins Far Lead", "8301", pin)
		self.addCleanup(frappe.delete_doc, "Lead", lead, force=True, ignore_permissions=True)
		for zone in (self.zone, None):
			waiting = portal_api.get_route_zone_pins(zone)["waiting"]
			self.assertIn(pin, waiting)
		self.assertEqual(portal_api.get_route_zone_pins()["properties"], [])

	def test_a_customer_gets_no_pins(self):
		frappe.set_user(self.email)
		with self.assertRaises(frappe.PermissionError):
			portal_api.get_route_zone_pins(self.zone)
