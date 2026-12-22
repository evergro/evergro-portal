"""The office closes visits, safely and without a burst of messages (spec 072)."""

import frappe
from frappe.desk.doctype.tag.tag import add_tag, remove_tag
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.api import staff as staff_api
from portal.evergro.report.visits_to_close.visits_to_close import execute
from portal.services import visit_changes, visit_hold
from portal.tests.dispatcher_utils import as_user, make_dispatcher
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_visit

EMAIL = "closing-customer@example.com"
ONE = "closing-one@example.com"
TWO = "closing-two@example.com"


class TestVisitClosing(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_dispatcher(ONE)
		make_dispatcher(TWO)
		cls.customer = make_customer_with_login(EMAIL, "Closing Customer")
		cls.address = make_address(cls.customer, "5 Closing Road")

	def setUp(self):
		frappe.db.delete("Service Visit", {"customer": self.customer})
		frappe.db.delete("Notification Log", {"for_user": EMAIL})

	def visit(self, days: int = -1, **values) -> str:
		day = add_days(nowdate(), days)
		return make_visit(self.customer, self.address, scheduled_date=day, **values).name

	def status(self, name: str) -> str:
		return frappe.db.get_value("Service Visit", name, "status")

	def told(self) -> list[str]:
		filters = {"for_user": EMAIL, "document_type": "Service Visit"}
		return frappe.get_all("Notification Log", filters=filters, pluck="document_name")

	def close(self, *names, user: str = ONE) -> dict:
		with as_user(user):
			return staff_api.close_visits(frappe.as_json(list(names)))

	def not_done(self, *names, reason: str = "The gate was locked.") -> dict:
		with as_user(ONE):
			return staff_api.mark_visits_not_done(list(names), reason)

	def test_the_list_holds_upcoming_visits_up_to_today(self):
		old, yesterday, today = self.visit(-9), self.visit(-1), self.visit(0)
		self.visit(3)
		self.visit(-2, status="Completed")
		rows = execute()[1]
		mine = {row["visit"]: row["note"] for row in rows if row["customer"] == self.customer}
		self.assertEqual(mine, {old: "", yesterday: "", today: "Today, no arrival yet"})

	def test_the_list_names_the_customer(self):
		visit = make_visit(self.customer, self.address, scheduled_date=nowdate())
		row = next(row for row in execute()[1] if row["visit"] == visit.name)
		self.assertEqual(
			row["customer_name"], frappe.db.get_value("Customer", self.customer, "customer_name")
		)

	def test_the_list_shows_the_window_and_the_crew(self):
		full = self.visit(0, window_start="08:00:00", window_end="12:00:00")
		frappe.get_doc(
			{
				"doctype": "Service Visit Crew Member",
				"parent": full,
				"parenttype": "Service Visit",
				"parentfield": "crew",
				"employee_name": "Sipho Dlamini",
			}
		).db_insert()
		bare = self.visit(-1)
		rows = {row["visit"]: row for row in execute()[1]}
		self.assertEqual((rows[full]["window"], rows[full]["crew"]), ("08:00\u201312:00", "Sipho Dlamini"))
		self.assertEqual((rows[bare]["window"], rows[bare]["crew"]), (None, None))

	def test_a_batch_tells_only_of_recent_visits(self):
		old, older, yesterday, today = self.visit(-9), self.visit(-2), self.visit(-1), self.visit(0)
		result = self.close(old, older, yesterday, today)
		self.assertEqual(len(result["closed"]), 4)
		self.assertEqual(sorted(self.told()), sorted([yesterday, today]))
		self.assertEqual(self.status(old), "Completed")
		self.assertIsNone(frappe.db.get_value("Service Visit", old, "finish_time"))

	def test_closing_twice_or_by_two_people_changes_nothing(self):
		name = self.visit()
		self.assertEqual(self.close(name)["closed"], [name])
		again = self.close(name, user=TWO)
		self.assertEqual((again["closed"], again["left"][0]["visit"]), ([], name))
		self.assertEqual(self.told(), [name])

	def test_rows_that_changed_while_the_list_was_open_are_left(self):
		moved, skipped, deleted, fine = self.visit(), self.visit(-2), self.visit(-3), self.visit(-4)
		new_visit = visit_changes.reschedule(moved, add_days(nowdate(), 6), "Rain")
		visit_changes.mark_skipped(skipped, "Plan ended")
		frappe.delete_doc("Service Visit", deleted, force=True, ignore_permissions=True)
		result = self.close(moved, skipped, deleted, fine, self.visit(5))
		self.assertEqual(result["closed"], [fine])
		self.assertEqual(len(result["left"]), 4)
		self.assertEqual(self.status(moved), "Rescheduled")
		self.assertEqual(self.status(new_visit), "Upcoming")
		self.assertEqual(self.status(skipped), "Skipped")

	def test_one_refused_visit_does_not_stop_the_others(self):
		broken, fine = self.visit(), self.visit(-2)
		# A visit that no longer passes validation: the end is before the start
		frappe.db.set_value("Service Visit", broken, {"window_start": "12:00", "window_end": "08:00"})
		result = self.close(broken, fine)
		self.assertEqual(result["closed"], [fine])
		self.assertEqual(self.status(broken), "Upcoming")

	def test_a_waiting_move_and_a_hold_are_not_completed(self):
		asked = self.visit()
		frappe.db.set_value("Service Visit", asked, "customer_request", visit_changes.REQUESTED)
		held = self.visit(-2)
		visit_hold.add_mark(held)
		result = self.close(asked, held)
		self.assertEqual(result["closed"], [])
		self.assertEqual(self.status(held), "Upcoming")
		self.assertEqual(len(self.not_done(asked, held)["closed"]), 2)

	def test_a_held_customer_is_left(self):
		frappe.db.set_single_value(visit_hold.SETTINGS, visit_hold.SWITCH, 1)
		add_tag("Service Paused", "Customer", self.customer)
		try:
			self.assertEqual(self.close(self.visit(0))["closed"], [])
		finally:
			remove_tag("Service Paused", "Customer", self.customer)
			frappe.db.set_single_value(visit_hold.SETTINGS, visit_hold.SWITCH, 0)

	def test_did_not_happen_needs_a_reason_and_tells_only_of_recent_ones(self):
		old, yesterday = self.visit(-9), self.visit(-1)
		with self.assertRaises(frappe.ValidationError):
			self.not_done(yesterday, reason="  ")
		self.not_done(old, yesterday)
		self.assertEqual(self.status(old), "Skipped")
		self.assertEqual(frappe.db.get_value("Service Visit", old, "reason"), "The gate was locked.")
		self.assertEqual(self.told(), [yesterday])
		body = frappe.db.get_value("Notification Log", {"document_name": yesterday}, "email_content")
		self.assertIn("The gate was locked.", body)

	def test_a_customer_is_refused(self):
		name = self.visit()
		with as_user(EMAIL):
			with self.assertRaises(frappe.PermissionError):
				staff_api.close_visits([name])
			with self.assertRaises(frappe.PermissionError):
				staff_api.mark_visits_not_done([name], "I say so")
		self.assertEqual(self.status(name), "Upcoming")

	def test_a_plan_pause_skips_its_visits_off_the_list(self):
		name = self.visit()
		visit_changes.mark_skipped(name, "Plan paused")
		self.assertNotIn(name, [row["visit"] for row in execute()[1]])
