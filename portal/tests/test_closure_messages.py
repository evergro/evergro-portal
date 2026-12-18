"""The winter rest heads-up and welcome-back messages (spec 061 Decision 26)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate

from portal.services import closure_messages
from portal.tests.plan_utils import make_running_plan, set_closure

EMAIL = "closure-message@example.com"
SETTINGS = "Evergro Portal Settings"
LOG = "Notification Log"


class ClosureMessageCase(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value(SETTINGS, {"service_visit_weeks_ahead": 8, "closure_heads_up_days": 14})
		self.customer, self.address, self.subscription = make_running_plan(EMAIL, "1 Closure Message Road")
		self.user = frappe.db.get_value("Portal User", {"parent": self.customer}, "user")

	def tearDown(self):
		frappe.db.delete("Service Closure", {"parent": SETTINGS})
		# The database is rolled back once for the class, so each test clears its own logs
		frappe.db.delete(LOG, {"for_user": self.user})

	def get_count(self, kind: str) -> int:
		return frappe.db.count(LOG, {"for_user": self.user, "type": kind})

	def test_the_heads_up_goes_once_inside_the_days_before(self):
		set_closure(add_days(getdate(), 10), add_days(getdate(), 30))
		closure_messages.send_closure_messages()
		closure_messages.send_closure_messages()
		self.assertEqual(self.get_count(closure_messages.HEADS_UP), 1)
		self.assertEqual(self.get_count(closure_messages.WELCOME_BACK), 0)

	def test_no_heads_up_before_the_window_or_after_the_start(self):
		set_closure(add_days(getdate(), 20), add_days(getdate(), 40))
		closure_messages.send_closure_messages()
		set_closure(add_days(getdate(), -3), add_days(getdate(), 30))
		closure_messages.send_closure_messages()
		self.assertEqual(self.get_count(closure_messages.HEADS_UP), 0)

	def test_the_welcome_back_goes_once_in_the_last_week_and_names_the_next_visit(self):
		set_closure(add_days(getdate(), -20), add_days(getdate(), 4))
		closure_messages.send_closure_messages()
		closure_messages.send_closure_messages()
		self.assertEqual(self.get_count(closure_messages.WELCOME_BACK), 1)
		body = frappe.db.get_value(
			LOG, {"for_user": self.user, "type": closure_messages.WELCOME_BACK}, "email_content"
		)
		self.assertIn("Your next visit is", body)

	def test_a_cancelling_plan_is_not_told(self):
		frappe.db.set_value("Subscription", self.subscription, "cancel_at_period_end", 1)
		set_closure(add_days(getdate(), 10), add_days(getdate(), 30))
		closure_messages.send_closure_messages()
		self.assertEqual(self.get_count(closure_messages.HEADS_UP), 0)

	def test_each_closure_is_told_once_so_the_next_year_is_told_again(self):
		set_closure(add_days(getdate(), 10), add_days(getdate(), 30))
		closure_messages.send_closure_messages()
		first = frappe.db.get_value(
			LOG, {"for_user": self.user, "type": closure_messages.HEADS_UP}, "document_name"
		)
		set_closure(add_days(getdate(), 11), add_days(getdate(), 31))
		closure_messages.send_closure_messages()
		self.assertEqual(self.get_count(closure_messages.HEADS_UP), 2)
		self.assertTrue(first)
