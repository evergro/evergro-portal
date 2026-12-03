"""Demand by area and the alert when a zone covers waiting people (spec 027, Phase 3)."""

import json

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.evergro.report.waitlist_by_area import waitlist_by_area
from portal.services import offer_property, referral_signup
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_property_location import rectangle
from portal.tests.utils import make_user

CODES = ("8101", "8102")
AGENT = "waitlist-agent@example.com"
# Far from every other test's pins
HERE = {"lat": -25.0, "lng": 30.0}
ZONE = [
	{"lat": -24.99, "lng": 29.99},
	{"lat": -24.99, "lng": 30.02},
	{"lat": -25.02, "lng": 30.02},
	{"lat": -25.02, "lng": 29.99},
]


def make_waiting(name: str, postal_code: str, pin: dict, metres: int = 20, status: str = "Waitlist") -> str:
	friend = {
		"name": name,
		"phone": "",
		"email": f"{name.lower().replace(' ', '-')}@example.com",
		"address": f"{name} Street",
		"suburb": "Waitville",
		"city": "Polokwane",
		"postal_code": postal_code,
	}
	lead = referral_signup.make_lead(friend, "Offer page")
	frappe.db.set_value("CRM Lead", lead, "status", status)
	shapes = [{"type": "grass", "path": rectangle(pin["lat"], pin["lng"], metres, metres)}]
	offer_property.save_property(lead, friend, {"pin": pin, "shapes": shapes})
	return lead


class WaitlistReportCase(FrappeTestCase):
	def setUp(self):
		use_notes_rates()
		offer_property.make_waitlist_status()
		for address in frappe.get_all("Address", filters={"pincode": ["in", CODES]}, pluck="name"):
			frappe.delete_doc("Address", address, ignore_permissions=True, force=True)
		frappe.db.delete("CRM Lead", {"email": ["like", "wait-%@example.com"]})
		frappe.db.delete("Route Zone", {"zone_name": ["like", "Waitlist zone%"]})


class TestReport(WaitlistReportCase):
	def get_rows(self, **filters):
		_columns, rows = waitlist_by_area.execute({"status": "Waitlist", **filters})
		return {row["postal_code"]: row for row in rows if row["postal_code"] in CODES}

	def test_three_leads_in_two_postal_codes_give_two_rows(self):
		make_waiting("Wait One", "8101", HERE)
		make_waiting("Wait Two", "8101", {"lat": -25.001, "lng": 30.0})
		make_waiting("Wait Three", "8102", {"lat": -25.01, "lng": 30.01}, metres=30)
		rows = self.get_rows()
		self.assertEqual((rows["8101"]["leads"], rows["8102"]["leads"]), (2, 1))
		self.assertAlmostEqual(rows["8101"]["lawn"], 800, delta=20)
		self.assertAlmostEqual(rows["8102"]["lawn"], 900, delta=20)
		# 400 m² of lawn: 200 x R0.80 + 200 x R0.55 = R270 a visit, 4 visits, two lawns
		self.assertAlmostEqual(rows["8101"]["value"], 2160, delta=30)
		self.assertIn("/app/crm-lead?name=", rows["8101"]["open"])

	def test_a_converted_lead_is_left_out_by_the_default_status(self):
		make_waiting("Wait Four", "8101", HERE)
		make_waiting("Wait Five", "8101", HERE, status="Qualified")
		self.assertEqual(self.get_rows()["8101"]["leads"], 1)
		_columns, every = waitlist_by_area.execute({"status": ""})
		self.assertEqual(next(row for row in every if row["postal_code"] == "8101")["leads"], 2)


class TestZoneAlert(WaitlistReportCase):
	def setUp(self):
		super().setUp()
		make_user(AGENT, "Waitlist Agent")
		frappe.db.set_single_value("Evergro Portal Settings", "quote_follow_up_agent", AGENT)
		frappe.db.delete("ToDo", {"reference_type": "Route Zone"})

	def make_zone(self, **values):
		return frappe.get_doc(
			{
				"doctype": "Route Zone",
				"zone_name": f"Waitlist zone {frappe.generate_hash(length=4)}",
				"weekday": "Friday",
				"is_active": 1,
				"boundary": json.dumps(ZONE),
				**values,
			}
		).insert(ignore_permissions=True)

	def todos(self, zone):
		return frappe.get_all(
			"ToDo",
			filters={"reference_type": "Route Zone", "reference_name": zone.name},
			fields=["description", "allocated_to"],
		)

	def test_a_zone_over_two_waiting_pins_makes_one_todo_and_an_unchanged_save_none(self):
		make_waiting("Wait Six", "8101", HERE)
		make_waiting("Wait Seven", "8102", {"lat": -25.01, "lng": 30.01})
		make_waiting("Wait Far", "8102", {"lat": -26.0, "lng": 30.0})
		zone = self.make_zone()
		[todo] = self.todos(zone)
		self.assertIn("2 people on the waitlist", todo.description)
		self.assertEqual(todo.allocated_to, AGENT)
		zone.reload()
		zone.save(ignore_permissions=True)
		self.assertEqual(len(self.todos(zone)), 1)

	def test_switching_a_zone_on_counts_again(self):
		make_waiting("Wait Eight", "8101", HERE)
		zone = self.make_zone(is_active=0)
		self.assertEqual(self.todos(zone), [])
		zone.is_active = 1
		zone.save(ignore_permissions=True)
		self.assertEqual(len(self.todos(zone)), 1)

	def test_no_agent_writes_an_error_log(self):
		make_waiting("Wait Nine", "8101", HERE)
		frappe.db.set_single_value("Evergro Portal Settings", "quote_follow_up_agent", None)
		errors = frappe.db.count("Error Log", {"method": "Waitlist in a zone has no agent"})
		zone = self.make_zone()
		self.assertEqual(self.todos(zone), [])
		self.assertEqual(
			frappe.db.count("Error Log", {"method": "Waitlist in a zone has no agent"}), errors + 1
		)
