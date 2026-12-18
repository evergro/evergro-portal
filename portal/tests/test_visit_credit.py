"""The visit guarantee: a paid week with no completed visit is credited off the next invoice (spec 061 Decision 30)."""

import math

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, getdate

from portal.services import plan_access, visit_credit
from portal.tests.plan_utils import SERVICE_VISIT, get_visit_dates, make_running_plan, set_closure

EMAIL = "credit-plan@example.com"


def move_visit_to(name: str, day) -> None:
	frappe.db.set_value(SERVICE_VISIT, name, "scheduled_date", day)


class CreditCase(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value("Evergro Portal Settings", "service_visit_weeks_ahead", 6)
		frappe.db.set_single_value("Evergro Portal Settings", "visit_credit_rounding", "Nearest rand")
		frappe.db.set_single_value("Evergro Portal Settings", "visit_credit_look_back_days", 35)
		self.customer, self.address, self.name = make_running_plan(EMAIL, "1 Credit Road")
		self.subscription = frappe.get_doc("Subscription", self.name)
		self.last_week = add_days(getdate(), -9)
		first = frappe.get_all(
			SERVICE_VISIT, {"subscription": self.name}, pluck="name", order_by="scheduled_date asc"
		)
		self.visit = first[0]
		move_visit_to(self.visit, self.last_week)

	def tearDown(self):
		frappe.db.delete("Service Closure", {"parent": "Evergro Portal Settings"})

	def get_expected(self, rounded=True) -> float:
		visits = frappe.db.count(
			SERVICE_VISIT,
			{
				"subscription": self.name,
				"status": ["!=", "Rescheduled"],
				"scheduled_date": [
					"between",
					[
						self.last_week.replace(day=1),
						add_days(add_months(self.last_week.replace(day=1), 1), -1),
					],
				],
			},
		)
		amount = plan_access.get_monthly_price(self.subscription) / visits
		return float(math.floor(amount + 0.5) if rounded else math.floor(amount))

	def test_a_missed_paid_week_is_credited_the_monthly_price_over_that_months_visits_rounded(self):
		self.assertEqual(visit_credit.raise_credits_for_subscription(self.subscription), [self.visit])
		row = frappe.db.get_value(SERVICE_VISIT, self.visit, ["status", "credit_amount"], as_dict=True)
		self.assertEqual(row.status, "Skipped")
		self.assertEqual(row.credit_amount, self.get_expected())
		self.assertGreater(row.credit_amount, 0)

	def test_the_rounding_setting_is_followed(self):
		frappe.db.set_single_value("Evergro Portal Settings", "visit_credit_rounding", "Round down")
		visit_credit.raise_credits_for_subscription(self.subscription)
		self.assertEqual(
			frappe.db.get_value(SERVICE_VISIT, self.visit, "credit_amount"), self.get_expected(False)
		)

	def test_running_twice_credits_the_visit_once(self):
		visit_credit.raise_credits_for_subscription(self.subscription)
		self.assertEqual(visit_credit.raise_credits_for_subscription(self.subscription), [])
		self.assertEqual(
			frappe.db.count("Notification Log", {"type": "Visit Credit", "document_name": self.visit}), 1
		)

	def test_a_week_with_a_completed_visit_gets_no_credit(self):
		other = frappe.get_all(
			SERVICE_VISIT, {"subscription": self.name, "name": ["!=", self.visit]}, pluck="name"
		)[0]
		move_visit_to(other, add_days(self.last_week, 1) if self.last_week.weekday() < 6 else self.last_week)
		frappe.db.set_value(SERVICE_VISIT, other, "status", "Completed")
		self.assertEqual(visit_credit.raise_credits_for_subscription(self.subscription), [])

	def test_a_visit_the_customer_skipped_gets_no_credit(self):
		frappe.db.set_value(SERVICE_VISIT, self.visit, "customer_request", "Skipped by customer")
		self.assertEqual(visit_credit.raise_credits_for_subscription(self.subscription), [])

	def test_a_visit_in_the_winter_rest_gets_no_credit(self):
		set_closure(add_days(self.last_week, -2), add_days(self.last_week, 2))
		self.assertEqual(visit_credit.raise_credits_for_subscription(self.subscription), [])

	def test_a_visit_in_a_pause_gets_no_credit(self):
		frappe.db.set_value(
			"Subscription",
			self.name,
			{
				"custom_paused_from": add_days(self.last_week, -3),
				"custom_paused_until": add_days(self.last_week, 20),
			},
		)
		subscription = frappe.get_doc("Subscription", self.name)
		self.assertEqual(visit_credit.raise_credits_for_subscription(subscription), [])

	def test_the_current_week_is_not_credited_yet(self):
		move_visit_to(self.visit, getdate())
		self.assertEqual(visit_credit.raise_credits_for_subscription(self.subscription), [])

	def test_the_next_invoice_takes_the_credit_once(self):
		visit_credit.raise_credits_for_subscription(self.subscription)
		credit = frappe.db.get_value(SERVICE_VISIT, self.visit, "credit_amount")
		invoice = self.bill_today()
		doc = frappe.get_doc("Sales Invoice", invoice)
		self.assertEqual(doc.discount_amount, credit)
		self.assertIn("credit", doc.remarks)
		self.assertEqual(frappe.db.get_value(SERVICE_VISIT, self.visit, "credit_invoice"), invoice)
		self.assertEqual(visit_credit.get_pending_credits(self.name), [])

	def bill_today(self) -> str:
		"""Makes the subscription's invoice for a period that starts today, the way the daily job does."""
		today = getdate()
		frappe.db.set_value(
			"Subscription",
			self.name,
			{
				"start_date": today,
				"current_invoice_start": today,
				"current_invoice_end": add_days(add_months(today, 1), -1),
			},
		)
		frappe.get_doc("Subscription", self.name).process(today)
		return frappe.db.get_value(
			"Sales Invoice", {"subscription": self.name}, "name", order_by="creation desc"
		)
