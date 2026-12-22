"""Service Visits from subscriptions on the zone's weekday (spec 021)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, nowdate

from portal.services import public_holidays, visit_schedule
from portal.services.route_zones import get_first_zone_day
from portal.tests.test_route_zones import SQUARE, make_zone
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import (
	make_address,
	make_employee,
	make_plan,
	make_service_item,
	make_subscription,
)

SETTINGS = "Evergro Portal Settings"
ITEM = "Zone Visit Lawn"


class TestVisitSchedule(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("zone-visits@example.com", "Zone Visits")
		make_service_item(ITEM, target_rate=200)
		cls.weekly = make_plan("Zone weekly plan", ITEM, 800, 4)
		cls.fortnightly = make_plan("Zone fortnightly plan", ITEM, 500, 2)

	def setUp(self):
		frappe.db.delete("Route Zone")
		frappe.db.set_single_value(SETTINGS, "service_visit_weeks_ahead", 4)
		self.zone = make_zone("Square", SQUARE, weekday="Tuesday")
		self.address = make_address(self.customer, line="1 Zone Road", address_type="Shipping")
		frappe.db.set_value("Address", self.address, "custom_route_zone", self.zone)

	def make_subscription(self, plan: str, start=None, end=None, is_on: int = 1) -> str:
		name = make_subscription(self.customer, plan, service_address=self.address)
		# Set straight in the table, so ERPNext makes no invoice for a start in the past
		frappe.db.set_value(
			"Subscription",
			name,
			{
				"start_date": start or nowdate(),
				"end_date": end,
				"status": "Active",
				"custom_create_service_visits": is_on,
			},
		)
		return name

	def get_dates(self, subscription: str) -> list:
		return sorted(frappe.get_all("Service Visit", {"subscription": subscription}, pluck="scheduled_date"))

	def test_weekly_makes_a_visit_each_zone_weekday_for_the_weeks_ahead(self):
		subscription = self.make_subscription(self.weekly)
		visit_schedule.create_visits()
		dates = self.get_dates(subscription)
		first = get_first_zone_day("Tuesday", nowdate())
		self.assertEqual(dates, [add_days(first, 7 * week) for week in range(len(dates))])
		self.assertIn(len(dates), (4, 5))
		self.assertTrue(all(day.weekday() == 1 for day in dates))
		visit = frappe.get_doc("Service Visit", {"subscription": subscription})
		self.assertEqual(
			(visit.customer, visit.address, visit.status, visit.service),
			(self.customer, self.address, "Upcoming", ITEM),
		)

	def test_a_day_on_the_default_holiday_list_gets_no_visit(self):
		subscription = self.make_subscription(self.weekly)
		first = get_first_zone_day("Tuesday", nowdate())
		holiday_list = public_holidays.get_holiday_list()
		self.assertTrue(holiday_list, "the test site has a default Holiday List")
		holiday = frappe.get_doc(
			{
				"doctype": "Holiday",
				"parent": holiday_list,
				"parenttype": "Holiday List",
				"parentfield": "holidays",
				"holiday_date": add_days(first, 7),
				"description": "_Test Winter break",
			}
		).insert(ignore_permissions=True)
		self.addCleanup(lambda: frappe.delete_doc("Holiday", holiday.name, force=True))
		visit_schedule.create_visits()
		dates = self.get_dates(subscription)
		self.assertIn(first, dates)
		self.assertNotIn(add_days(first, 7), dates)
		self.assertIn(add_days(first, 14), dates)

	def test_a_second_run_adds_nothing(self):
		subscription = self.make_subscription(self.weekly)
		visit_schedule.create_visits()
		before = self.get_dates(subscription)
		self.assertEqual(visit_schedule.create_visits_for_subscription(subscription), [])
		self.assertEqual(self.get_dates(subscription), before)

	def test_fortnightly_counts_from_the_start_so_every_run_gives_the_same_dates(self):
		start = add_days(nowdate(), -7)
		subscription = self.make_subscription(self.fortnightly, start=start)
		visit_schedule.create_visits()
		first = get_first_zone_day("Tuesday", start)
		for day in self.get_dates(subscription):
			self.assertEqual((day - first).days % 14, 0)
			self.assertGreaterEqual(day, getdate())

	def test_a_rescheduled_visit_is_not_made_again(self):
		subscription = self.make_subscription(self.weekly)
		first = get_first_zone_day("Tuesday", nowdate())
		moved = frappe.get_doc(
			{
				"doctype": "Service Visit",
				"customer": self.customer,
				"address": self.address,
				"subscription": subscription,
				"scheduled_date": add_days(first, 1),
			}
		).insert(ignore_permissions=True)
		frappe.get_doc(
			{
				"doctype": "Service Visit",
				"customer": self.customer,
				"address": self.address,
				"subscription": subscription,
				"scheduled_date": first,
				"status": "Rescheduled",
				"reason": "Rain",
				"rescheduled_to": moved.name,
			}
		).insert(ignore_permissions=True)
		visit_schedule.create_visits_for_subscription(subscription)
		self.assertEqual(
			frappe.db.count("Service Visit", {"subscription": subscription, "scheduled_date": first}), 1
		)

	def test_a_visit_moved_into_a_later_week_leaves_that_weeks_own_visit(self):
		# Spec 042: the customer moved this week's visit to next Wednesday; next Tuesday still comes
		subscription = self.make_subscription(self.weekly)
		first = get_first_zone_day("Tuesday", nowdate())
		values = {"doctype": "Service Visit", "customer": self.customer, "address": self.address}
		moved = frappe.get_doc({**values, "subscription": subscription, "scheduled_date": add_days(first, 8)})
		moved.insert(ignore_permissions=True)
		frappe.get_doc(
			{
				**values,
				"subscription": subscription,
				"scheduled_date": first,
				"status": "Rescheduled",
				"reason": "Moved at your request.",
				"rescheduled_to": moved.name,
			}
		).insert(ignore_permissions=True)
		visit_schedule.create_visits_for_subscription(subscription)
		self.assertIn(add_days(first, 7), self.get_dates(subscription))

	def test_a_week_that_already_has_a_visit_gets_no_second_one(self):
		# A visit typed by hand on the Thursday counts for that week, so no Tuesday is added
		subscription = self.make_subscription(self.weekly)
		first = get_first_zone_day("Tuesday", nowdate())
		frappe.get_doc(
			{
				"doctype": "Service Visit",
				"customer": self.customer,
				"address": self.address,
				"subscription": subscription,
				"scheduled_date": add_days(first, 2),
			}
		).insert(ignore_permissions=True)
		visit_schedule.create_visits_for_subscription(subscription)
		self.assertNotIn(first, self.get_dates(subscription))
		self.assertIn(add_days(first, 7), self.get_dates(subscription))

	def test_nothing_after_the_end_date(self):
		subscription = self.make_subscription(self.weekly, end=add_days(nowdate(), 10))
		visit_schedule.create_visits()
		self.assertTrue(all(day <= getdate(add_days(nowdate(), 10)) for day in self.get_dates(subscription)))
		self.assertLessEqual(len(self.get_dates(subscription)), 2)

	def test_without_the_check_nothing_is_made(self):
		subscription = self.make_subscription(self.weekly, is_on=0)
		visit_schedule.create_visits()
		self.assertEqual(self.get_dates(subscription), [])

	def test_an_address_without_a_zone_is_logged_and_the_next_subscription_still_gets_its_visits(self):
		other = make_address(self.customer, line="2 No Zone Road", address_type="Shipping")
		broken = make_subscription(self.customer, self.weekly, service_address=other)
		frappe.db.set_value(
			"Subscription",
			broken,
			{"start_date": nowdate(), "status": "Active", "custom_create_service_visits": 1},
		)
		working = self.make_subscription(self.weekly)
		visit_schedule.create_visits()
		self.assertEqual(self.get_dates(broken), [])
		self.assertTrue(self.get_dates(working))
		self.assertTrue(frappe.db.exists("Error Log", {"method": f"Service visits not created for {broken}"}))

	def test_the_crew_comes_from_the_zone_employee_group(self):
		employees = [make_employee("Zone Sipho"), make_employee("Zone Thabo")]
		group = frappe.get_doc(
			{
				"doctype": "Employee Group",
				"employee_group_name": "Zone test crew",
				"employee_list": [{"employee": e} for e in employees],
			}
		)
		if not frappe.db.exists("Employee Group", "Zone test crew"):
			group.insert(ignore_permissions=True)
		frappe.db.set_value("Route Zone", self.zone, "crew", "Zone test crew")
		subscription = self.make_subscription(self.weekly)
		visit_schedule.create_visits_for_subscription(subscription)
		visit = frappe.get_doc("Service Visit", {"subscription": subscription})
		self.assertEqual([row.employee for row in visit.crew], employees)

	def test_a_frequency_that_does_not_fit_a_weekday_is_refused(self):
		plan = make_plan("Zone three a month", ITEM, 600, 3)
		subscription = self.make_subscription(plan)
		with self.assertRaisesRegex(frappe.ValidationError, "3 visits a month"):
			visit_schedule.create_visits_for_subscription(subscription)

	def test_create_visits_now_says_why_a_plan_gets_none(self):
		from portal.api.visit_schedule import create_visits_now

		subscription = self.make_subscription(self.weekly)
		frappe.db.set_value("Customer", self.customer, "custom_sign_up_unpaid", 1)
		self.addCleanup(frappe.db.set_value, "Customer", self.customer, "custom_sign_up_unpaid", 0)
		self.assertRaisesRegex(frappe.ValidationError, "sign-up is paid", create_visits_now, subscription)
		frappe.db.set_value("Customer", self.customer, "custom_sign_up_unpaid", 0)
		frappe.db.set_value("Subscription", subscription, "status", "Cancelled")
		self.assertRaisesRegex(frappe.ValidationError, "cancelled", create_visits_now, subscription)

	def test_staff_only_for_create_visits_now(self):
		from portal.api.visit_schedule import create_visits_now

		subscription = self.make_subscription(self.weekly)
		frappe.set_user("zone-visits@example.com")
		try:
			with self.assertRaises(frappe.PermissionError):
				create_visits_now(subscription)
		finally:
			frappe.set_user("Administrator")
		self.assertTrue(create_visits_now(subscription))
