"""Pause and plan changes from the portal (spec 061 Phase 6, spec 065). A customer cannot cancel in the portal."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, getdate

from portal.services import plan_access, plan_change, plan_pause, plan_upgrade, visit_schedule
from portal.tests.plan_utils import SERVICE_VISIT, get_visit_dates, make_running_plan
from portal.tests.utils import make_customer_with_login

EMAIL = "selfservice-plan@example.com"
SETTINGS = "Evergro Portal Settings"


class SelfServiceCase(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		for field, value in (
			("service_visit_weeks_ahead", 6),
			("pause_maximum_months", 3),
			("pause_maximum_per_year", 1),
			("pause_fee_per_month", 100),
			("pause_reminder_days", 7),
		):
			frappe.db.set_single_value(SETTINGS, field, value)
		self.customer, self.address, self.name = make_running_plan(EMAIL, "1 Self Service Road")
		frappe.db.delete("Comment", {"reference_doctype": "Subscription", "reference_name": self.name})

	def subscription(self):
		return frappe.get_doc("Subscription", self.name)


class TestPause(SelfServiceCase):
	def test_a_pause_sets_the_window_skips_visits_and_stops_new_ones(self):
		result = plan_pause.pause(self.name, self.customer, 2)
		subscription = self.subscription()
		start = getdate(subscription.custom_paused_from)
		self.assertEqual(getdate(subscription.custom_paused_until), add_months(start, 2))
		self.assertEqual(result["resumesOn"], str(add_months(start, 2)))
		inside = [
			day
			for day in get_visit_dates(self.name, ("Upcoming", "Skipped"))
			if start <= day < add_months(start, 2)
		]
		self.assertEqual(
			get_visit_dates(self.name), [day for day in get_visit_dates(self.name) if day not in inside]
		)
		visit_schedule.create_visits_for_subscription(self.name, is_announced=False)
		self.assertTrue(
			all(not plan_pause.is_paused_on(subscription, day) for day in get_visit_dates(self.name))
		)
		self.assertEqual(
			frappe.db.count("Notification Log", {"type": "Plan Paused", "document_name": self.name}), 1
		)

	def test_a_paused_month_bills_only_the_pause_fee(self):
		plan_pause.pause(self.name, self.customer, 1)
		line = plan_pause.get_fee_line(self.subscription())
		self.assertEqual((line["item_code"], line["rate"], line["qty"]), ("SVC-PAUSE-FEE", 100, 1))
		items = self.subscription().get_items_from_plans(self.subscription().plans)
		self.assertEqual([row["item_code"] for row in items], ["SVC-PAUSE-FEE"])

	def test_the_fee_follows_the_setting(self):
		frappe.db.set_single_value(SETTINGS, "pause_fee_per_month", 150)
		plan_pause.pause(self.name, self.customer, 1)
		self.assertEqual(plan_pause.get_fee_line(self.subscription())["rate"], 150)

	def test_the_length_must_be_inside_the_settings(self):
		for months in (0, 4):
			with self.assertRaises(plan_pause.PauseNotAllowed):
				plan_pause.pause(self.name, self.customer, months)

	def test_a_second_pause_in_a_year_is_refused(self):
		plan_pause.pause(self.name, self.customer, 1)
		# The first pause is over
		frappe.db.set_value(
			"Subscription",
			self.name,
			{"custom_paused_from": add_days(getdate(), -40), "custom_paused_until": add_days(getdate(), -10)},
		)
		with self.assertRaises(plan_pause.PauseNotAllowed) as caught:
			plan_pause.pause(self.name, self.customer, 1)
		self.assertIn("12 months", str(caught.exception))

	def test_another_customers_plan_is_not_found(self):
		other = make_customer_with_login("selfservice-other@example.com", "Self Service Other")
		for call in (
			lambda: plan_pause.pause(self.name, other, 1),
			lambda: plan_pause.get_options(self.name, other),
			lambda: plan_upgrade.get_link(self.name, other),
		):
			with self.assertRaises(frappe.DoesNotExistError):
				call()

	def test_the_reminder_goes_once_seven_days_before_and_can_be_confirmed(self):
		plan_pause.pause(self.name, self.customer, 1)
		frappe.db.set_value("Subscription", self.name, "custom_paused_until", add_days(getdate(), 7))
		plan_pause.send_resume_reminders()
		plan_pause.send_resume_reminders()
		self.assertEqual(
			frappe.db.count("Notification Log", {"type": "Plan Resume Reminder", "document_name": self.name}),
			1,
		)
		state = plan_pause.confirm_resume(self.name, self.customer)
		self.assertTrue(state["isConfirmed"])

	def test_no_reminder_before_the_days(self):
		plan_pause.pause(self.name, self.customer, 3)
		plan_pause.send_resume_reminders()
		self.assertEqual(
			frappe.db.count("Notification Log", {"type": "Plan Resume Reminder", "document_name": self.name}),
			0,
		)


class TestPauseOwnsTheVisitRule(SelfServiceCase):
	"""Whatever makes visits (the daily job, a plan change, a resume) leaves the pause window empty (spec 065)."""

	def setUp(self):
		super().setUp()
		frappe.db.set_single_value(SETTINGS, "service_visit_weeks_ahead", 20)
		frappe.db.set_value("Subscription", self.name, "custom_create_service_visits", 1)
		visit_schedule.create_visits_for_subscription(self.name, is_announced=False)

	def window(self):
		subscription = self.subscription()
		return getdate(subscription.custom_paused_from), getdate(subscription.custom_paused_until)

	def visits_inside(self, statuses=("Upcoming",)):
		start, end = self.window()
		return [day for day in get_visit_dates(self.name, statuses) if start <= day < end]

	def test_visits_made_before_the_pause_are_skipped_and_none_come_back_on_the_daily_job(self):
		self.assertTrue(get_visit_dates(self.name))
		plan_pause.pause(self.name, self.customer, 2)
		self.assertEqual(self.visits_inside(), [])
		self.assertTrue(self.visits_inside(("Skipped",)))
		visit_schedule.create_visits()
		self.assertEqual(self.visits_inside(), [])

	def test_visits_are_made_again_after_the_pause_ends(self):
		plan_pause.pause(self.name, self.customer, 1)
		visit_schedule.create_visits_for_subscription(self.name, is_announced=False)
		_start, end = self.window()
		self.assertTrue([day for day in get_visit_dates(self.name) if day >= end])

	def test_a_plan_change_applied_during_the_pause_makes_no_visit_inside_it(self):
		plan_pause.pause(self.name, self.customer, 2)
		pick = {"package": "PKG-STANDARD", "frequency": "Fortnightly"}
		plan_change.change(self.name, self.customer, pick["package"], pick["frequency"])
		frappe.db.set_value("Subscription", self.name, "custom_pending_change_from", getdate())
		plan_change.apply_due_changes()
		self.assertIsNone(self.subscription().custom_pending_change_from)
		self.assertEqual(self.visits_inside(), [])

	def test_a_pause_ended_early_gives_back_the_visits_from_its_new_end_only(self):
		today = getdate()
		plan_pause.pause(self.name, self.customer, 3)
		_start, end = self.window()
		frappe.db.set_value(
			"Subscription",
			self.name,
			{"custom_paused_from": add_days(today, -3), "current_invoice_start": add_days(today, 5)},
		)
		plan_pause.resume_early(self.name, self.customer)
		new_end = add_days(today, 5)
		self.assertEqual(self.visits_inside(), [])
		self.assertTrue([day for day in get_visit_dates(self.name) if new_end <= day < end])

	def test_a_pause_taken_back_before_it_starts_leaves_no_pause_window(self):
		before = get_visit_dates(self.name)
		plan_pause.pause(self.name, self.customer, 2)
		plan_pause.cancel_pause(self.name, self.customer)
		self.assertIsNone(self.subscription().custom_paused_from)
		self.assertEqual(get_visit_dates(self.name), before)


class TestEndAPauseEarly(SelfServiceCase):
	def setUp(self):
		super().setUp()
		frappe.db.set_value("Subscription", self.name, "custom_create_service_visits", 1)

	def test_a_pause_that_has_not_started_can_be_cancelled_and_gives_the_visits_back(self):
		before = get_visit_dates(self.name)
		plan_pause.pause(self.name, self.customer, 2)
		self.assertTrue(plan_pause.get_state(self.subscription())["canCancel"])
		self.assertLess(len(get_visit_dates(self.name)), len(before))
		self.assertIsNone(plan_pause.cancel_pause(self.name, self.customer))
		self.assertFalse(self.subscription().custom_paused_until)
		self.assertEqual(get_visit_dates(self.name), before)
		# No "your visit was skipped" beside the visit that came back
		self.assertEqual(
			frappe.db.count("Service Visit", {"subscription": self.name, "status": "Skipped"}), 0
		)
		self.assertEqual(
			frappe.db.count("Notification Log", {"type": "Plan Resumed", "document_name": self.name}), 1
		)

	def test_a_cancelled_pause_does_not_use_up_the_year(self):
		plan_pause.pause(self.name, self.customer, 1)
		plan_pause.cancel_pause(self.name, self.customer)
		self.assertEqual(plan_pause.get_pauses_in_last_year(self.subscription()), 0)
		plan_pause.pause(self.name, self.customer, 1)

	def test_a_pause_that_has_started_cannot_be_cancelled_only_ended_early(self):
		self.start_a_pause()
		with self.assertRaises(plan_pause.PauseNotAllowed):
			plan_pause.cancel_pause(self.name, self.customer)

	def start_a_pause(self):
		"""A pause that began ten days ago and ends in two months, with the next unbilled day in five days."""
		today = getdate()
		frappe.db.set_value(
			"Subscription",
			self.name,
			{
				"custom_paused_from": add_days(today, -10),
				"custom_paused_until": add_days(today, 60),
				"current_invoice_start": add_days(today, 5),
			},
		)

	def test_a_started_pause_ends_at_the_first_unbilled_day_and_visits_come_back(self):
		self.start_a_pause()
		subscription = self.subscription()
		self.assertEqual(plan_pause.get_state(subscription)["canCancel"], False)
		state = plan_pause.resume_early(self.name, self.customer)
		resume = add_days(getdate(), 5)
		self.assertEqual(self.subscription().custom_paused_until, resume)
		self.assertFalse(plan_pause.is_paused_on(self.subscription(), resume))
		self.assertTrue(plan_pause.is_paused_on(self.subscription(), add_days(resume, -1)))
		self.assertEqual(state["resumesOn"], str(resume))
		self.assertIsNone(state["earlyResumeOnText"])
		self.assertEqual(plan_pause.get_pauses_in_last_year(self.subscription()), 0)
		self.assertEqual(
			frappe.db.count("Notification Log", {"type": "Plan Resumed", "document_name": self.name}), 1
		)

	def test_a_pause_that_already_ends_at_the_first_unbilled_day_cannot_end_earlier(self):
		self.start_a_pause()
		frappe.db.set_value("Subscription", self.name, "custom_paused_until", add_days(getdate(), 5))
		with self.assertRaises(plan_pause.PauseNotAllowed):
			plan_pause.resume_early(self.name, self.customer)

	def test_another_customers_plan_is_not_found(self):
		other = make_customer_with_login("selfservice-early@example.com", "Self Service Early")
		for call in (plan_pause.cancel_pause, plan_pause.resume_early):
			with self.assertRaises(frappe.DoesNotExistError):
				call(self.name, other)


class TestStaffCancel(SelfServiceCase):
	"""Staff end a plan in Desk (`cancel_at_period_end`); the portal has no cancel of its own (spec 065)."""

	def end_the_plan(self):
		frappe.db.set_value("Subscription", self.name, "cancel_at_period_end", 1)

	def test_visits_stop_at_the_end_of_the_paid_month(self):
		before = get_visit_dates(self.name)
		self.end_the_plan()
		frappe.db.set_single_value(SETTINGS, "service_visit_weeks_ahead", 12)
		visit_schedule.create_visits_for_subscription(self.name, is_announced=False)
		paid_until = plan_access.get_paid_until(self.subscription())
		self.assertTrue(all(day <= paid_until for day in get_visit_dates(self.name) if day not in before))
		subscription = self.subscription()
		self.assertFalse(subscription.can_generate_new_invoice(subscription.current_invoice_start))

	def test_the_subscription_is_cancelled_at_the_end_of_the_paid_month(self):
		self.end_the_plan()
		subscription = self.subscription()
		subscription.process(subscription.current_invoice_end)
		self.assertEqual(self.subscription().status, "Cancelled")

	def test_an_ending_plan_cannot_be_paused_or_changed(self):
		self.end_the_plan()
		with self.assertRaises(plan_pause.PauseNotAllowed):
			plan_pause.pause(self.name, self.customer, 1)
		with self.assertRaises(plan_change.ChangeNotAllowed):
			plan_change.change(self.name, self.customer, "any", "Weekly")

	def test_the_portal_has_no_cancel(self):
		from portal.api import plan as plan_api

		self.assertFalse(hasattr(plan_api, "cancel_plan"))
		self.assertFalse(hasattr(plan_api, "get_cancel_info"))


class TestChange(SelfServiceCase):
	"""`plan_change.change` is what an accepted upgrade quote calls (spec 065)."""

	def pick_other(self) -> dict:
		return {"package": "PKG-STANDARD", "frequency": "Fortnightly"}

	def test_the_start_date_is_the_next_period(self):
		self.assertEqual(
			plan_change.get_effective_date(self.subscription()),
			plan_access.get_next_period_start(self.subscription()),
		)

	def test_a_change_waits_for_the_next_period_then_applies_and_makes_the_new_visits(self):
		pick = self.pick_other()
		preview = plan_change.get_preview(self.name, self.customer, pick["package"], pick["frequency"])
		self.assertEqual(preview["visitsPerMonth"], 2)
		before = self.subscription().plans[0].plan
		plan_change.change(self.name, self.customer, pick["package"], pick["frequency"])
		self.assertEqual(self.subscription().plans[0].plan, before)
		effective = getdate(self.subscription().custom_pending_change_from)
		self.assertTrue(all(day < effective for day in get_visit_dates(self.name)))
		frappe.db.set_single_value(SETTINGS, "service_visit_weeks_ahead", 12)
		frappe.db.set_value("Subscription", self.name, "custom_pending_change_from", getdate())
		plan_change.apply_due_changes()
		subscription = self.subscription()
		self.assertIsNone(subscription.custom_pending_change_from)
		self.assertNotEqual(subscription.plans[0].plan, before)

	def test_a_property_without_a_route_zone_still_changes_plan(self):
		"""Many production properties have none. The bill must follow the change all the same (spec 070)."""
		pick, before = self.pick_other(), self.subscription().plans[0].plan
		plan_change.change(self.name, self.customer, pick["package"], pick["frequency"])
		frappe.db.set_value("Subscription", self.name, "custom_pending_change_from", getdate())
		address = self.subscription().custom_service_address
		frappe.db.set_value("Address", address, "custom_route_zone", None)
		plan_change.apply_change(self.subscription())
		self.assertNotEqual(self.subscription().plans[0].plan, before)

	def test_the_same_plan_and_a_second_change_are_refused(self):
		current = plan_change.get_current(self.subscription())
		with self.assertRaises(plan_change.ChangeNotAllowed):
			plan_change.change(self.name, self.customer, current["package"], current["frequency"])
		pick = self.pick_other()
		plan_change.change(self.name, self.customer, pick["package"], pick["frequency"])
		with self.assertRaises(plan_change.ChangeNotAllowed):
			plan_change.change(self.name, self.customer, pick["package"], pick["frequency"])


class TestPlanApi(SelfServiceCase):
	def tearDown(self):
		frappe.set_user("Administrator")
		super().tearDown()

	def test_the_session_customer_sees_their_plan_and_not_another_ones(self):
		from portal.api import plan as plan_api

		frappe.set_user(EMAIL)
		cards = plan_api.get_plans()
		self.assertEqual([card["id"] for card in cards], [self.name])
		self.assertGreater(cards[0]["perMonth"], 0)
		make_customer_with_login("selfservice-api-other@example.com", "Api Other")
		frappe.set_user("selfservice-api-other@example.com")
		self.assertEqual(plan_api.get_plans(), [])
		with self.assertRaises(frappe.DoesNotExistError):
			plan_api.get_pause_options(self.name)

	def test_the_property_shows_the_plan_with_its_state_and_a_link_back_to_it(self):
		from portal.services import properties

		plans = properties.get_plans(self.address, self.customer)
		self.assertTrue(plans)
		self.assertTrue(all(plan["subscription"] == self.name and plan["pause"] is None for plan in plans))
		plan_pause.pause(self.name, self.customer, 1)
		(plan, *_rest) = properties.get_plans(self.address, self.customer)
		self.assertEqual(
			plan["pause"]["resumesOn"], str(plan_access.get_state(self.subscription())["pause"]["resumesOn"])
		)
		frappe.db.set_value("Subscription", self.name, "cancel_at_period_end", 1)
		self.assertTrue(properties.get_plans(self.address, self.customer)[0]["isEnding"])
		link = plan_access.get_plan_link(self.subscription())
		self.assertTrue(link.startswith("/portal/account/properties/"))

	def test_a_guest_is_refused(self):
		from portal.api import plan as plan_api

		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			plan_api.get_plans()
