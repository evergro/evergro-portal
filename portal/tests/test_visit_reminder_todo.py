"""The 17:30 ToDo of visits still open (spec 072)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal import hooks
from portal.api import staff as staff_api
from portal.services import visit_change_alerts, visit_reminder
from portal.tests.dispatcher_utils import as_user, make_dispatcher
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_visit

ONE = "todo-one@example.com"
TWO = "todo-two@example.com"
RECIPIENTS = "portal.services.visit_reminder.get_recipients"


class TestVisitReminderTodo(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_dispatcher(ONE)
		make_dispatcher(TWO)
		cls.customer = make_customer_with_login("todo-customer@example.com", "Todo Customer")
		cls.address = make_address(cls.customer, "6 Todo Road")

	def setUp(self):
		# Rolled back with the test: only this test's visits are open
		frappe.db.delete("Service Visit")
		frappe.db.delete("ToDo", visit_reminder.REFERENCE)
		# Only these two are Dispatchers, whatever the site has
		frappe.db.delete("Has Role", {"role": "Dispatcher", "parent": ["not in", [ONE, TWO]]})

	def visit(self, days: int = -1) -> str:
		day = add_days(nowdate(), days)
		return make_visit(self.customer, self.address, scheduled_date=day).name

	def todos(self, status: str = "Open") -> list:
		return frappe.get_all(
			"ToDo",
			filters={**visit_reminder.REFERENCE, "status": status},
			fields=["name", "allocated_to", "description"],
			order_by="allocated_to asc",
		)

	def test_the_job_runs_at_half_past_five(self):
		self.assertIn("portal.services.visit_reminder.remind", hooks.scheduler_events["cron"]["30 17 * * *"])

	def test_one_todo_each_updated_and_never_piled_up(self):
		old, today, later = self.visit(-3), self.visit(0), self.visit(4)
		visit_reminder.remind()
		first = self.todos()
		self.assertEqual([todo.allocated_to for todo in first], [ONE, TWO])
		self.assertIn(old, first[0].description)
		self.assertIn(today, first[0].description)
		self.assertNotIn(later, first[0].description)
		new = self.visit(-1)
		visit_reminder.remind()
		second = self.todos()
		self.assertEqual([todo.name for todo in second], [todo.name for todo in first])
		self.assertIn(new, second[0].description)

	def test_closing_the_last_visit_closes_the_todos(self):
		name = self.visit()
		visit_reminder.remind()
		with as_user(ONE):
			staff_api.close_visits([name])
		self.assertEqual(self.todos(), [])
		self.assertEqual(len(self.todos("Closed")), 2)

	def test_closing_makes_no_todo_of_its_own(self):
		first, _second = self.visit(), self.visit(-2)
		with as_user(ONE):
			staff_api.close_visits([first])
		self.assertEqual(self.todos(), [])

	def test_without_a_dispatcher_those_who_can_write_get_it(self):
		frappe.db.delete("Has Role", {"role": "Dispatcher"})
		writers = visit_change_alerts.get_accepting_users()
		self.assertEqual(visit_reminder.get_recipients(), writers)
		self.assertTrue(writers)

	def test_someone_who_is_no_longer_a_dispatcher_loses_the_todo(self):
		self.visit()
		visit_reminder.remind()
		with patch(RECIPIENTS, return_value=[ONE]):
			visit_reminder.remind()
		self.assertEqual([todo.allocated_to for todo in self.todos()], [ONE])

	def test_no_email_is_queued(self):
		self.visit()
		before = frappe.db.count("Email Queue")
		visit_reminder.remind()
		self.assertEqual(frappe.db.count("Email Queue"), before)
