"""Staff cancel a plan in Desk and its visits end with it (spec 067)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, getdate

from portal.services import plan_access, plan_end, plan_pause, visit_schedule
from portal.tests.plan_utils import SERVICE_VISIT, get_visit_dates, make_running_plan

EMAIL = "plan-end@example.com"
SETTINGS = "Evergro Portal Settings"


class TestPlanEnd(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value(SETTINGS, "service_visit_weeks_ahead", 8)
		self.customer, self.address, self.name = make_running_plan(EMAIL, "1 Plan End Road")
		visit_schedule.create_visits_for_subscription(self.name, is_announced=False)
		frappe.db.delete("Notification Log", {"document_type": "Subscription", "document_name": self.name})

	def subscription(self):
		return frappe.get_doc("Subscription", self.name)

	def cancel(self, skip_all=0):
		self.subscription().cancel_subscription(skip_all_visits=skip_all)

	def get_skipped(self):
		return get_visit_dates(self.name, ("Skipped",))

	def get_messages(self):
		return frappe.db.count("Notification Log", {"type": "Visit Skipped", "document_name": self.name})

	def test_a_cancel_mid_period_keeps_the_paid_month_and_skips_the_rest(self):
		paid_until = plan_access.get_paid_until(self.subscription())
		upcoming = get_visit_dates(self.name)
		self.assertTrue(
			any(day > paid_until for day in upcoming), "the test needs visits after the paid month"
		)
		self.cancel()
		self.assertEqual(get_visit_dates(self.name), [day for day in upcoming if day <= paid_until])
		self.assertEqual(self.get_skipped(), [day for day in upcoming if day > paid_until])
		reasons = set(
			frappe.get_all(SERVICE_VISIT, {"subscription": self.name, "status": "Skipped"}, pluck="reason")
		)
		self.assertEqual(reasons, {"Plan ended"})
		self.assertEqual(self.get_messages(), len(self.customer_users()))

	def customer_users(self):
		from portal.services import customer_notifications

		return customer_notifications.get_customer_users(self.customer)

	def test_skip_all_skips_every_upcoming_visit(self):
		upcoming = get_visit_dates(self.name)
		self.cancel(skip_all=1)
		self.assertEqual(get_visit_dates(self.name), [])
		self.assertEqual(self.get_skipped(), upcoming)

	def test_completed_in_progress_and_already_skipped_visits_are_never_touched(self):
		names = frappe.get_all(
			SERVICE_VISIT,
			{"subscription": self.name, "status": "Upcoming"},
			pluck="name",
			order_by="scheduled_date asc",
		)
		frappe.db.set_value(SERVICE_VISIT, names[0], "status", "Completed")
		frappe.db.set_value(SERVICE_VISIT, names[1], "status", "In Progress")
		frappe.db.set_value(SERVICE_VISIT, names[2], {"status": "Skipped", "reason": "Customer asked"})
		self.cancel(skip_all=1)
		statuses = [frappe.db.get_value(SERVICE_VISIT, name, "status") for name in names[:3]]
		self.assertEqual(statuses, ["Completed", "In Progress", "Skipped"])
		self.assertEqual(frappe.db.get_value(SERVICE_VISIT, names[2], "reason"), "Customer asked")

	def test_a_cancel_while_paused_leaves_the_pause_skips_alone(self):
		plan_pause.pause(self.name, self.customer, 1)
		paused = self.get_skipped()
		self.assertTrue(paused)
		self.cancel(skip_all=1)
		for name in frappe.get_all(
			SERVICE_VISIT, {"subscription": self.name, "scheduled_date": ["in", paused]}, pluck="name"
		):
			self.assertEqual(frappe.db.get_value(SERVICE_VISIT, name, "reason"), plan_pause.REASON)

	def test_cancelling_twice_skips_and_tells_once(self):
		self.cancel()
		skipped = self.get_skipped()
		messages = self.get_messages()
		with self.assertRaises(frappe.ValidationError):
			self.cancel()
		self.assertEqual(plan_end.end_visits(self.subscription()), 0)
		self.assertEqual((self.get_skipped(), self.get_messages()), (skipped, messages))

	def test_no_visit_is_made_for_a_cancelled_plan_later(self):
		self.cancel(skip_all=1)
		before = frappe.db.count(SERVICE_VISIT, {"subscription": self.name})
		self.assertEqual(visit_schedule.create_visits_for_subscription(self.name, is_announced=False), [])
		self.assertEqual(frappe.db.count(SERVICE_VISIT, {"subscription": self.name}), before)

	def test_a_plan_with_no_visits_cancels_and_sends_nothing(self):
		frappe.db.delete(SERVICE_VISIT, {"subscription": self.name})
		self.cancel()
		self.assertEqual(self.subscription().status, "Cancelled")
		self.assertEqual(self.get_messages(), 0)
