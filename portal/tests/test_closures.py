"""The winter rest and a rained-off day (spec 061 Phase 10 and Decisions 25, 30 and 32)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate

from portal.services import closures, rain_delay, visit_schedule
from portal.tests.plan_utils import SERVICE_VISIT, get_visit_dates, make_running_plan, set_closure
from portal.tests.test_route_zones import make_zone

EMAIL = "closure-plan@example.com"
ZONE = "_Test Closure Zone"


class ClosureCase(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value("Evergro Portal Settings", "service_visit_weeks_ahead", 6)
		self.customer, self.address, self.subscription = make_running_plan(EMAIL, "1 Closure Road")
		self.zone = self.move_to_own_zone()

	def move_to_own_zone(self) -> str:
		"""Other tests leave plans in the shared test zone; a rained-off day would move their visits too."""
		if not frappe.db.exists("Route Zone", ZONE):
			make_zone(ZONE, weekday="Wednesday", catch_up_weekday="Friday")
		frappe.db.set_value("Address", self.address, "custom_route_zone", ZONE)
		frappe.db.delete(SERVICE_VISIT, {"subscription": self.subscription})
		visit_schedule.create_visits_for_subscription(self.subscription, is_announced=False)
		return ZONE

	def tearDown(self):
		frappe.db.delete("Service Closure", {"parent": "Evergro Portal Settings"})

	def test_no_visit_is_made_inside_the_closure(self):
		dates = get_visit_dates(self.subscription)
		self.assertGreaterEqual(len(dates), 5)
		set_closure(dates[1], add_days(dates[2], 3))
		# Marks and then regenerates: nothing new lands in the closure
		closures.skip_visits_in_closures()
		visit_schedule.create_visits_for_subscription(self.subscription, is_announced=False)
		self.assertTrue(all(not closures.is_closed(day) for day in get_visit_dates(self.subscription)))

	def test_the_generator_leaves_out_closure_days(self):
		dates = get_visit_dates(self.subscription)
		set_closure(dates[1], dates[3])
		subscription = frappe.get_doc("Subscription", self.subscription)
		made = visit_schedule.get_visit_dates(subscription, "Wednesday")
		self.assertTrue(made)
		self.assertTrue(all(not closures.is_closed(day) for day in made))
		self.assertNotIn(dates[2], made)

	def test_existing_visits_in_the_closure_are_skipped_never_deleted(self):
		dates = get_visit_dates(self.subscription)
		before = frappe.db.count(SERVICE_VISIT, {"subscription": self.subscription})
		set_closure(dates[1], dates[2])
		closures.skip_visits_in_closures()
		closures.skip_visits_in_closures()
		self.assertEqual(frappe.db.count(SERVICE_VISIT, {"subscription": self.subscription}), before)
		skipped = get_visit_dates(self.subscription, ("Skipped",))
		self.assertEqual(skipped, [dates[1], dates[2]])
		self.assertEqual(
			frappe.db.get_value(
				SERVICE_VISIT, {"scheduled_date": dates[1], "subscription": self.subscription}, "reason"
			),
			closures.REASON,
		)

	def test_generating_twice_after_a_closure_adds_nothing(self):
		dates = get_visit_dates(self.subscription)
		set_closure(dates[1], dates[2])
		closures.skip_visits_in_closures()
		visit_schedule.create_visits_for_subscription(self.subscription, is_announced=False)
		count = frappe.db.count(SERVICE_VISIT, {"subscription": self.subscription})
		visit_schedule.create_visits_for_subscription(self.subscription, is_announced=False)
		self.assertEqual(frappe.db.count(SERVICE_VISIT, {"subscription": self.subscription}), count)

	def test_a_rained_off_day_moves_visits_to_the_catch_up_day_in_the_same_week(self):
		day = get_visit_dates(self.subscription)[1]
		result = rain_delay.mark_day_rained_off(self.zone, day)
		self.assertEqual(result["moved"], 1)
		self.assertTrue(result["isSameWeek"])
		moved = get_visit_dates(self.subscription)
		catch_up = add_days(day, (4 - day.weekday()))
		self.assertIn(catch_up, moved)
		self.assertNotIn(day, moved)
		self.assertEqual(
			frappe.db.count("Notification Log", {"type": "Visit Rain Delay", "document_type": SERVICE_VISIT}),
			1,
		)

	def test_the_catch_up_day_in_the_closure_sends_the_visit_to_the_next_open_day(self):
		day = get_visit_dates(self.subscription)[1]
		catch_up = add_days(day, 4 - day.weekday())
		set_closure(catch_up, add_days(catch_up, 20))
		new_day, is_same_week = rain_delay.get_new_day(self.zone, day)
		self.assertFalse(is_same_week)
		self.assertFalse(closures.is_closed(new_day))
		self.assertGreater(new_day, add_days(catch_up, 20))

	def test_a_rained_off_catch_up_day_goes_to_the_next_week(self):
		day = get_visit_dates(self.subscription)[1]
		catch_up = add_days(day, 4 - day.weekday())
		new_day, is_same_week = rain_delay.get_new_day(self.zone, catch_up)
		self.assertFalse(is_same_week)
		self.assertGreater(new_day, catch_up)
		self.assertEqual(new_day.strftime("%A"), frappe.db.get_value("Route Zone", self.zone, "weekday"))


class TestCatchUpTimeBudget(FrappeTestCase):
	"""The first rounds after the winter rest get longer to do a stop (spec 061 Decision 29)."""

	def make_budget_for(self, day) -> float:
		subscription = frappe.get_doc("Subscription", self.subscription)
		return visit_schedule.make_visit(subscription, day, []).budgeted_hours

	def setUp(self):
		frappe.set_user("Administrator")
		self.customer, self.address, self.subscription = make_running_plan(
			"catch-up-plan@example.com", "1 Catch Up Road"
		)
		frappe.db.set_single_value(
			"Evergro Portal Settings", {"catch_up_extra_minutes_per_stop": 30, "catch_up_round_count": 2}
		)
		self.ended = add_days(getdate(), 20)
		set_closure(add_days(self.ended, -20), self.ended)

	def tearDown(self):
		frappe.db.delete("Service Closure", {"parent": "Evergro Portal Settings"})

	def test_a_visit_in_the_first_two_weeks_after_the_closure_gets_the_extra_minutes(self):
		normal = self.make_budget_for(add_days(self.ended, 15))
		self.assertEqual(self.make_budget_for(add_days(self.ended, 3)), normal + 0.5)
		self.assertEqual(self.make_budget_for(add_days(self.ended, 14)), normal + 0.5)

	def test_a_visit_inside_or_long_after_the_closure_gets_none(self):
		normal = self.make_budget_for(add_days(self.ended, 15))
		self.assertEqual(self.make_budget_for(add_days(self.ended, 21)), normal)

	def test_zero_extra_minutes_changes_nothing(self):
		frappe.db.set_single_value("Evergro Portal Settings", "catch_up_extra_minutes_per_stop", 0)
		self.assertEqual(
			self.make_budget_for(add_days(self.ended, 3)), self.make_budget_for(add_days(self.ended, 15))
		)
