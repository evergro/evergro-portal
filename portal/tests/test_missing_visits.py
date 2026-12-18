"""The daily check for a paid week with no visit at all (spec 061 Decision 30)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate

from portal.services import missing_visits
from portal.tests.plan_utils import SERVICE_VISIT, make_running_plan, set_closure
from portal.tests.test_property_quotation import make_staff

EMAIL = "missing-visits@example.com"
SETTINGS = "Evergro Portal Settings"


class TestMissingVisits(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value(
			SETTINGS, {"service_visit_weeks_ahead": 4, "visit_credit_look_back_days": 35}
		)
		self.staff = make_staff()
		frappe.get_doc("User", self.staff).add_roles("System Manager")
		self.customer, self.address, self.name = make_running_plan(EMAIL, "1 Missing Road")
		# A plan that started 5 weeks ago and has made no visit since
		frappe.db.set_value("Subscription", self.name, "start_date", add_days(getdate(), -35))
		frappe.db.delete(SERVICE_VISIT, {"subscription": self.name})

	def tearDown(self):
		frappe.db.delete("Service Closure", {"parent": SETTINGS})
		frappe.db.delete("ToDo", {"reference_type": "Subscription", "reference_name": self.name})

	def get_todos(self) -> list:
		return frappe.get_all(
			"ToDo",
			filters={
				"reference_type": "Subscription",
				"reference_name": self.name,
				"allocated_to": self.staff,
			},
			pluck="name",
		)

	def get_weeks(self) -> list:
		return missing_visits.get_missing_weeks(frappe.get_doc("Subscription", self.name))

	def test_every_ended_week_without_a_visit_gets_one_todo(self):
		weeks = self.get_weeks()
		self.assertGreaterEqual(len(weeks), 3)
		missing_visits.check_for_missing_visits()
		self.assertEqual(len(self.get_todos()), len(weeks))

	def test_running_twice_makes_no_second_todo_even_after_staff_close_it(self):
		missing_visits.check_for_missing_visits()
		for name in self.get_todos():
			frappe.db.set_value("ToDo", name, "status", "Closed")
		count = len(self.get_todos())
		missing_visits.check_for_missing_visits()
		self.assertEqual(len(self.get_todos()), count)

	def test_a_week_with_a_visit_gets_none(self):
		weeks = self.get_weeks()
		frappe.get_doc(
			{
				"doctype": SERVICE_VISIT,
				"customer": self.customer,
				"address": self.address,
				"subscription": self.name,
				"scheduled_date": weeks[0],
				"status": "Skipped",
				"reason": "Test",
			}
		).insert(ignore_permissions=True)
		self.assertNotIn(weeks[0], [week for week in self.get_weeks() if week == weeks[0]])
		self.assertEqual(len(self.get_weeks()), len(weeks) - 1)

	def test_a_week_in_the_winter_rest_gets_none(self):
		weeks = self.get_weeks()
		set_closure(weeks[0], add_days(weeks[0], 6))
		self.assertNotIn(weeks[0], self.get_weeks())

	def test_a_paused_week_gets_none(self):
		weeks = self.get_weeks()
		frappe.db.set_value(
			"Subscription",
			self.name,
			{"custom_paused_from": add_days(weeks[0], -1), "custom_paused_until": add_days(weeks[0], 20)},
		)
		self.assertTrue(set(weeks[:3]).isdisjoint(self.get_weeks()))
