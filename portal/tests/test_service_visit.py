from unittest.mock import patch

import frappe
from frappe.model.delete_doc import delete_dynamic_links
from frappe.tests.utils import FrappeTestCase

from portal.install import check_shared_doctypes
from portal.services import customer_notifications
from portal.services.offer_pricing import ADD_ON_GROUP
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import (
	COMPANY,
	make_address,
	make_employee,
	make_plan,
	make_service_item,
	make_subscription,
	make_visit,
)

SERVICE = "Test Weekly Lawn"


class TestServiceVisitRules(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("visit-rules@example.com", "Visit Rules Customer")
		cls.address = make_address(cls.customer)

	def test_a_valid_visit_saves(self):
		visit = make_visit(self.customer, self.address, window_start="09:00", window_end="11:00")
		self.assertEqual(visit.status, "Upcoming")
		self.assertTrue(visit.name.startswith("SV-"))

	def test_blank_times_stay_blank(self):
		# Frappe fills an empty Time field with the time of saving, which would show an upcoming visit as arrived
		visit = make_visit(self.customer, self.address)
		visit.reload()
		for fieldname in ("window_start", "window_end", "arrival_time", "finish_time"):
			self.assertIsNone(visit.get(fieldname), fieldname)

	def test_a_deleted_visits_late_clean_up_leaves_the_next_visits_notifications(self):
		# On a site the clean-up of a deleted record's links runs in a worker, after later records are saved
		deleted = make_visit(self.customer, self.address).name
		with patch.object(frappe, "enqueue"):
			frappe.delete_doc("Service Visit", deleted, force=True)
		visit = make_visit(self.customer, self.address)
		logs = customer_notifications.notify(
			self.customer, "Visit Skipped", "Skipped", "Body", "/portal", ("Service Visit", visit.name)
		)
		delete_dynamic_links("Service Visit", deleted)
		self.assertTrue(logs)
		self.assertTrue(all(frappe.db.exists("Notification Log", log) for log in logs))
		self.assertNotEqual(visit.name, deleted)

	def test_skipped_needs_a_reason(self):
		with self.assertRaisesRegex(frappe.ValidationError, "needs a reason"):
			make_visit(self.customer, self.address, status="Skipped")
		make_visit(self.customer, self.address, status="Skipped", reason="Gate was locked")

	def test_rescheduled_needs_a_reason_and_the_new_visit(self):
		new_visit = make_visit(self.customer, self.address)
		with self.assertRaisesRegex(frappe.ValidationError, "needs a reason"):
			make_visit(self.customer, self.address, status="Rescheduled", rescheduled_to=new_visit.name)
		with self.assertRaisesRegex(frappe.ValidationError, "needs the new visit"):
			make_visit(self.customer, self.address, status="Rescheduled", reason="Rain")
		moved = make_visit(
			self.customer, self.address, status="Rescheduled", reason="Rain", rescheduled_to=new_visit.name
		)
		self.assertEqual(moved.rescheduled_to, new_visit.name)

	def test_rescheduled_to_must_be_the_same_customer(self):
		other = make_customer_with_login("visit-rules-other@example.com", "Visit Rules Other")
		their_visit = make_visit(other, make_address(other))
		with self.assertRaisesRegex(frappe.ValidationError, "same customer"):
			make_visit(
				self.customer,
				self.address,
				status="Rescheduled",
				reason="Rain",
				rescheduled_to=their_visit.name,
			)

	def test_finish_must_be_after_arrival(self):
		with self.assertRaisesRegex(frappe.ValidationError, "must be after"):
			make_visit(self.customer, self.address, arrival_time="10:00", finish_time="09:30")
		# Compared as times, not text: "9:00" comes after "10:00" as text
		make_visit(self.customer, self.address, arrival_time="9:00", finish_time="10:00")

	def test_window_end_must_be_after_start(self):
		with self.assertRaisesRegex(frappe.ValidationError, "must be after"):
			make_visit(self.customer, self.address, window_start="11:00", window_end="09:00")

	def test_an_employee_is_on_the_crew_once(self):
		sipho = make_employee("Sipho")
		with self.assertRaisesRegex(frappe.ValidationError, "crew once"):
			make_visit(self.customer, self.address, crew=[{"employee": sipho}, {"employee": sipho}])

	def test_the_portal_fields_exist(self):
		check_shared_doctypes()


class TestServiceVisitBudget(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("visit-budget@example.com", "Visit Budget Customer")
		cls.address = make_address(cls.customer)
		make_service_item(SERVICE, target_rate=200)
		# R800 a month for four weekly visits is R200 a visit
		cls.plan = make_plan("Test Weekly Lawn R800", SERVICE, monthly_cost=800, visits_per_month=4)
		cls.subscription = make_subscription(cls.customer, cls.plan)
		cls.sipho, cls.thabo, cls.lerato = (make_employee(name) for name in ("Sipho", "Thabo", "Lerato"))

	def setUp(self):
		frappe.db.set_value("Item", SERVICE, "custom_target_hourly_rate", 200)

	def budget_visit(self, **values):
		return make_visit(self.customer, self.address, subscription=self.subscription, **values)

	def test_r800_a_month_four_visits_at_r200_an_hour_is_one_hour(self):
		visit = self.budget_visit()
		self.assertEqual(visit.service, SERVICE)
		self.assertEqual(visit.visit_revenue, 200)
		self.assertEqual(visit.target_rate, 200)
		self.assertEqual(visit.budgeted_hours, 1)

	def test_quantity_multiplies_the_revenue(self):
		visit = make_visit(
			self.customer, self.address, subscription=make_subscription(self.customer, self.plan, qty=2)
		)
		self.assertEqual(visit.budgeted_hours, 2)

	def test_two_crew_get_half_an_hour_each(self):
		visit = self.budget_visit(crew=[{"employee": self.sipho}, {"employee": self.thabo}])
		self.assertEqual([member.allocated_hours for member in visit.crew], [0.5, 0.5])

	def test_three_crew_get_a_third_each(self):
		crew = [{"employee": self.sipho}, {"employee": self.thabo}, {"employee": self.lerato}]
		visit = self.budget_visit(crew=crew)
		self.assertEqual([member.allocated_hours for member in visit.crew], [0.33, 0.33, 0.33])

	def test_the_company_rate_is_used_when_the_item_has_none(self):
		frappe.db.set_value("Item", SERVICE, "custom_target_hourly_rate", 0)
		frappe.db.set_value("Company", COMPANY, "custom_default_target_hourly_rate", 100)
		self.assertEqual(self.budget_visit().budgeted_hours, 2)

	def test_the_item_rate_beats_the_company_rate(self):
		frappe.db.set_value("Company", COMPANY, "custom_default_target_hourly_rate", 100)
		self.assertEqual(self.budget_visit().target_rate, 200)

	def test_no_rate_anywhere_names_both_fields(self):
		frappe.db.set_value("Item", SERVICE, "custom_target_hourly_rate", 0)
		frappe.db.set_value("Company", COMPANY, "custom_default_target_hourly_rate", 0)
		with self.assertRaisesRegex(
			frappe.ValidationError, "custom_target_hourly_rate.*custom_default_target_hourly_rate"
		):
			self.budget_visit()

	def test_a_later_rate_change_does_not_rewrite_a_saved_visit(self):
		visit = self.budget_visit()
		frappe.db.set_value("Item", SERVICE, "custom_target_hourly_rate", 400)
		visit.reload()
		visit.summary = "Mowed"
		visit.save(ignore_permissions=True)
		self.assertEqual(visit.budgeted_hours, 1)

	def test_actual_hours_give_variance_and_revenue_per_man_hour(self):
		crew = [{"employee": self.sipho, "actual_hours": 0.75}, {"employee": self.thabo, "actual_hours": 0.5}]
		visit = self.budget_visit(crew=crew)
		self.assertEqual(visit.actual_man_hours, 1.25)
		self.assertEqual(visit.hours_variance, -0.25)
		self.assertEqual(visit.revenue_per_man_hour, 160)

	def test_a_crew_member_without_hours_counts_the_time_on_site(self):
		crew = [{"employee": self.sipho}, {"employee": self.thabo, "actual_hours": 1}]
		visit = self.budget_visit(arrival_time="09:00", finish_time="09:45", crew=crew)
		self.assertEqual(visit.actual_man_hours, 1.75)

	def test_no_subscription_leaves_the_budget_blank(self):
		visit = make_visit(self.customer, self.address, crew=[{"employee": self.sipho}])
		self.assertFalse(visit.budgeted_hours)
		self.assertFalse(visit.crew[0].allocated_hours)

	def test_a_plan_without_visits_per_month_names_the_field(self):
		plan = make_plan("Test No Visits Plan", SERVICE, monthly_cost=800)
		frappe.db.set_value("Subscription Plan", plan, "custom_visits_per_month", 0)
		with self.assertRaisesRegex(frappe.ValidationError, "custom_visits_per_month"):
			make_visit(self.customer, self.address, subscription=make_subscription(self.customer, plan))

	def test_a_blank_service_is_the_one_that_is_not_an_add_on(self):
		add_on = make_service_item("Test Visit Add On")
		frappe.db.set_value("Item", add_on, "item_group", ADD_ON_GROUP)
		subscription = frappe.get_doc("Subscription", make_subscription(self.customer, self.plan))
		subscription.append("plans", {"plan": make_plan("Test Visit Add On Plan", add_on, 250, 1), "qty": 1})
		subscription.save(ignore_permissions=True)
		visit = make_visit(self.customer, self.address, subscription=subscription.name)
		self.assertEqual(visit.service, SERVICE)
		# The add-on is not part of this visit's budget, as when staff pick the service
		self.assertEqual(visit.visit_revenue, 200)

	def test_someone_elses_subscription_is_refused(self):
		other = make_customer_with_login("visit-budget-other@example.com", "Visit Budget Other")
		with self.assertRaisesRegex(frappe.ValidationError, "is not for customer"):
			make_visit(self.customer, self.address, subscription=make_subscription(other, self.plan))
