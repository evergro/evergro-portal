"""A customer skips a visit or asks to move it; staff accept or decline (spec 042)."""

from datetime import datetime, timedelta
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, now_datetime

from portal.api import portal as portal_api
from portal.api import staff as staff_api
from portal.services import visit_change_raven, visit_changes
from portal.services.visit_change_alerts import get_accepting_users
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_visit

SETTINGS = "Evergro Portal Settings"
EMAIL = "visit-changes@example.com"
OTHER_EMAIL = "visit-changes-other@example.com"
STAFF = "visit-changes-staff@example.com"


def make_staff(email: str) -> str:
	if not frappe.db.exists("User", email):
		user = frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": "Visit Staff", "send_welcome_email": 0}
		).insert(ignore_permissions=True)
		user.add_roles("System Manager")
	return email


def next_weekday(days_ahead: int):
	day = add_days(getdate(), days_ahead)
	while day.weekday() > 4:
		day = add_days(day, 1)
	return day


class TestVisitChanges(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login(EMAIL, "Visit Changes Customer")
		cls.other = make_customer_with_login(OTHER_EMAIL, "Visit Changes Other")
		cls.address = make_address(cls.customer, "3 Skip Street")
		make_staff(STAFF)

	def setUp(self):
		frappe.db.set_single_value(SETTINGS, "skip_cut_off_hours", 0)
		frappe.db.set_single_value(SETTINGS, "reschedule_cut_off_hours", 48)
		frappe.db.set_single_value(SETTINGS, "reschedule_window_days", 14)
		frappe.db.delete("Service Visit", {"customer": ["in", [self.customer, self.other]]})
		frappe.set_user(EMAIL)

	def tearDown(self):
		frappe.set_user("Administrator")

	def visit(self, days_ahead: int, **values):
		window = {"window_start": "09:00", "window_end": "11:00"}
		return make_visit(
			self.customer,
			self.address,
			scheduled_date=add_days(getdate(), days_ahead),
			**{**window, **values},
		)

	def todos(self, visit: str, status: str = "Open") -> list:
		return frappe.get_all(
			"ToDo",
			filters={"reference_type": "Service Visit", "reference_name": visit, "status": status},
			pluck="allocated_to",
		)

	# Skip

	def test_skip_marks_the_visit_skipped_and_gives_every_accepting_user_a_todo(self):
		visit = self.visit(5)
		result = portal_api.skip_visit(visit.name)
		self.assertEqual(result["status"], "Skipped")
		self.assertEqual(result["request"]["state"], "Skipped by customer")
		self.assertFalse(result["canSkip"])
		self.assertIn("price does not change", result["reason"])
		users = get_accepting_users()
		self.assertIn(STAFF, users)
		self.assertGreater(len(users), 1)
		self.assertEqual(sorted(self.todos(visit.name)), sorted(users))

	def test_no_customer_gets_a_todo(self):
		self.assertNotIn(EMAIL, get_accepting_users())

	def test_a_visit_that_started_cannot_be_skipped(self):
		visit = self.visit(0, window_start=None, window_end=None)
		self.assertFalse(portal_api.get_visit(visit.name)["canSkip"])
		self.assertRaises(frappe.ValidationError, portal_api.skip_visit, visit.name)

	def test_the_skip_cut_off_is_a_setting(self):
		visit = self.visit(1)
		self.assertTrue(portal_api.get_visit(visit.name)["canSkip"])
		frappe.db.set_single_value(SETTINGS, "skip_cut_off_hours", 72)
		self.assertRaises(frappe.ValidationError, portal_api.skip_visit, visit.name)

	def test_a_completed_visit_cannot_be_skipped(self):
		visit = self.visit(3, status="Completed")
		self.assertRaises(frappe.ValidationError, portal_api.skip_visit, visit.name)

	def test_another_customers_visit_is_not_found(self):
		theirs = make_visit(self.other, make_address(self.other), scheduled_date=add_days(getdate(), 5))
		self.assertRaises(frappe.DoesNotExistError, portal_api.skip_visit, theirs.name)
		self.assertRaises(
			frappe.DoesNotExistError, portal_api.request_reschedule, theirs.name, str(next_weekday(3))
		)

	# Reschedule dates and cut-off

	def test_the_dates_are_weekdays_in_the_window_without_taken_days(self):
		visit = self.visit(5)
		taken = next_weekday(3)
		if taken == getdate(visit.scheduled_date):
			taken = next_weekday(4)
		self.visit((taken - getdate()).days)
		dates = [getdate(day["isoDate"]) for day in portal_api.get_visit(visit.name)["rescheduleDates"]]
		self.assertTrue(dates)
		self.assertTrue(all(day.weekday() < 5 for day in dates))
		self.assertTrue(all(getdate() < day <= add_days(getdate(), 14) for day in dates))
		self.assertNotIn(getdate(visit.scheduled_date), dates)
		self.assertNotIn(taken, dates)

	def test_a_move_needs_48_hours_notice(self):
		visit = self.visit(5)
		start = datetime.combine(getdate(visit.scheduled_date), datetime.min.time()) + timedelta(hours=9)
		with patch.object(visit_changes, "now_datetime", return_value=start - timedelta(hours=48)):
			self.assertFalse(portal_api.get_visit(visit.name)["canReschedule"])
			self.assertTrue(portal_api.get_visit(visit.name)["canSkip"])
		with patch.object(visit_changes, "now_datetime", return_value=start - timedelta(hours=48, minutes=1)):
			self.assertTrue(portal_api.get_visit(visit.name)["canReschedule"])

	def test_a_date_outside_the_list_is_refused(self):
		visit = self.visit(5)
		saturday = add_days(getdate(), (5 - getdate().weekday()) % 7 or 7)
		for day in (
			str(saturday),
			str(add_days(getdate(), 30)),
			"next week",
			str(getdate(visit.scheduled_date)),
		):
			self.assertRaises(frappe.ValidationError, portal_api.request_reschedule, visit.name, day)

	# Request, accept and decline

	def request(self, visit, note: str | None = "Party on Saturday"):
		day = portal_api.get_visit(visit.name)["rescheduleDates"][0]["isoDate"]
		return day, portal_api.request_reschedule(visit.name, day, note)

	def test_a_request_waits_and_alerts_staff(self):
		visit = self.visit(5)
		day, result = self.request(visit)
		self.assertEqual(result["status"], "Upcoming")
		self.assertEqual(result["request"]["state"], "Reschedule requested")
		self.assertEqual(result["request"]["note"], "Party on Saturday")
		self.assertFalse(result["canReschedule"])
		self.assertTrue(result["canSkip"])
		self.assertIn(STAFF, self.todos(visit.name))
		self.assertRaises(frappe.ValidationError, portal_api.request_reschedule, visit.name, day)

	def test_staff_accept_makes_the_new_visit_and_tells_the_customer(self):
		visit = self.visit(5, crew=[])
		day, _result = self.request(visit)
		frappe.set_user(STAFF)
		new_name = staff_api.accept_reschedule(visit.name)
		frappe.set_user(EMAIL)
		new_visit = portal_api.get_visit(new_name)
		self.assertEqual(new_visit["isoDate"], day)
		self.assertEqual(new_visit["status"], "Upcoming")
		self.assertEqual(new_visit["timeWindow"], portal_api.get_visit(visit.name)["timeWindow"])
		original = portal_api.get_visit(visit.name)
		self.assertEqual(original["status"], "Rescheduled")
		self.assertEqual(original["newVisitId"], new_name)
		self.assertEqual(original["request"]["state"], "Reschedule accepted")
		self.assertEqual(self.todos(visit.name), [])
		log = frappe.get_all(
			"Notification Log",
			filters={"for_user": EMAIL, "document_type": "Service Visit", "document_name": new_name},
			fields=["subject", "type"],
		)
		self.assertEqual(len(log), 1)
		self.assertEqual(log[0].type, "Visit Moved")
		self.assertEqual(log[0].subject, "Visit moved")

	def test_staff_decline_needs_a_reason_and_the_customer_may_ask_again(self):
		visit = self.visit(5)
		self.request(visit)
		frappe.set_user(STAFF)
		self.assertRaises(frappe.ValidationError, staff_api.decline_reschedule, visit.name, " ")
		staff_api.decline_reschedule(visit.name, "The crew is full that week.")
		frappe.set_user(EMAIL)
		result = portal_api.get_visit(visit.name)
		self.assertEqual(result["status"], "Upcoming")
		self.assertEqual(result["request"]["state"], "Reschedule declined")
		self.assertEqual(result["request"]["declineReason"], "The crew is full that week.")
		self.assertTrue(result["canReschedule"])
		self.assertEqual(self.todos(visit.name), [])
		self.assertTrue(
			frappe.db.exists("Notification Log", {"for_user": EMAIL, "document_name": visit.name})
		)

	def test_a_customer_cannot_answer_their_own_request(self):
		visit = self.visit(5)
		self.request(visit)
		self.assertRaises(frappe.PermissionError, staff_api.accept_reschedule, visit.name)
		self.assertRaises(frappe.PermissionError, staff_api.decline_reschedule, visit.name, "No")

	def test_a_visit_without_a_request_cannot_be_accepted(self):
		visit = self.visit(5)
		frappe.set_user(STAFF)
		self.assertRaises(frappe.ValidationError, staff_api.accept_reschedule, visit.name)

	def test_skipping_a_visit_with_a_waiting_move_closes_the_request(self):
		visit = self.visit(5)
		self.request(visit)
		result = portal_api.skip_visit(visit.name)
		self.assertIsNone(result["request"]["requestedDate"])
		self.assertIn(STAFF, self.todos(visit.name, "Closed"))
		self.assertIn(STAFF, self.todos(visit.name))

	def test_staff_skipping_a_visit_closes_its_request(self):
		"""The owner's bug of 2026-12-04: a visit skipped in Desk still said "Reschedule requested" (spec 045)."""
		visit = self.visit(5)
		day, _result = self.request(visit)
		frappe.set_user("Administrator")
		doc = frappe.get_doc("Service Visit", visit.name)
		doc.update({"status": "Skipped", "reason": "The crew is off that week."})
		doc.save()
		self.assertIsNone(doc.customer_request)
		self.assertEqual(str(doc.requested_date), day)
		self.assertEqual(self.todos(visit.name), [])
		self.assertIn(STAFF, self.todos(visit.name, "Closed"))
		frappe.set_user(EMAIL)
		self.assertIsNone(portal_api.get_visit(visit.name)["request"])

	def test_deleting_a_visit_closes_its_request(self):
		visit = self.visit(5)
		self.request(visit)
		frappe.set_user("Administrator")
		frappe.delete_doc("Service Visit", visit.name, force=True)
		self.assertEqual(self.todos(visit.name), [])

	def test_an_upcoming_visit_saved_by_staff_keeps_its_request(self):
		visit = self.visit(5)
		self.request(visit)
		frappe.set_user("Administrator")
		doc = frappe.get_doc("Service Visit", visit.name)
		doc.notes = "Gate code changed."
		doc.save()
		self.assertEqual(doc.customer_request, visit_changes.REQUESTED)
		self.assertIn(STAFF, self.todos(visit.name))

	def test_the_start_uses_the_window_or_midnight(self):
		visit = self.visit(2)
		self.assertEqual(visit_changes.get_start(visit).hour, 9)
		visit.window_start = None
		self.assertEqual(visit_changes.get_start(visit).hour, 0)
		self.assertLess(now_datetime(), visit_changes.get_start(visit))


class TestVisitChangesInRaven(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login(EMAIL, "Visit Changes Customer")
		cls.address = make_address(cls.customer, "5 Raven Road")
		frappe.get_doc("User", make_staff(STAFF)).add_roles("Raven User")
		visit_change_raven.set_up()
		cls.channel = visit_change_raven.get_channel(visit_change_raven.get_workspace())

	def tearDown(self):
		frappe.set_user("Administrator")

	def skip_a_visit(self) -> str:
		visit = make_visit(self.customer, self.address, scheduled_date=add_days(getdate(), 6))
		frappe.set_user(EMAIL)
		portal_api.skip_visit(visit.name)
		frappe.set_user("Administrator")
		return visit.name

	def messages(self, visit: str) -> list:
		return frappe.get_all(
			"Raven Message", filters={"channel_id": self.channel, "link_document": visit}, pluck="text"
		)

	def test_a_skip_is_posted_to_the_channel_by_the_bot(self):
		visit = self.skip_a_visit()
		self.assertEqual(len(self.messages(visit)), 1)
		self.assertIn("skipped the visit", self.messages(visit)[0])
		self.assertTrue(
			frappe.db.exists("Raven Channel Member", {"channel_id": self.channel, "user_id": STAFF})
		)
		self.assertFalse(
			frappe.db.exists("Raven Channel Member", {"channel_id": self.channel, "user_id": EMAIL})
		)

	def ask_to_move(self):
		visit = make_visit(
			self.customer,
			self.address,
			scheduled_date=add_days(getdate(), 6),
			window_start="09:00",
			window_end="11:00",
		)
		# Visit names come back after a rolled-back test; an older test's posts would be another thread
		frappe.db.delete("Raven Message", {"link_document": visit.name})
		frappe.set_user(EMAIL)
		day = portal_api.get_visit(visit.name)["rescheduleDates"][0]["isoDate"]
		portal_api.request_reschedule(visit.name, day)
		frappe.set_user("Administrator")
		return visit.name

	def thread(self, visit: str) -> tuple[str, list]:
		first = frappe.get_all(
			"Raven Message",
			filters={"channel_id": self.channel, "link_document": visit, "is_reply": 0},
			pluck="name",
		)
		self.assertEqual(len(first), 1)
		replies = frappe.get_all(
			"Raven Message",
			filters={"channel_id": self.channel, "linked_message": first[0], "is_reply": 1},
			pluck="text",
		)
		return first[0], replies

	def test_staff_skipping_a_requested_visit_replies_in_its_thread(self):
		visit = self.ask_to_move()
		doc = frappe.get_doc("Service Visit", visit)
		doc.update({"status": "Skipped", "reason": "Rain all week."})
		doc.save()
		_first, replies = self.thread(visit)
		self.assertEqual(len(replies), 1)
		self.assertIn("is closed: the visit was skipped", replies[0])

	def test_a_customer_skip_after_a_request_replies_in_its_thread(self):
		visit = self.ask_to_move()
		frappe.set_user(EMAIL)
		portal_api.skip_visit(visit)
		frappe.set_user("Administrator")
		_first, replies = self.thread(visit)
		self.assertEqual(len(replies), 1)
		self.assertIn("skipped the visit", replies[0])

	def test_deleting_a_requested_visit_says_it_was_cancelled(self):
		visit = self.ask_to_move()
		first, _replies = self.thread(visit)
		frappe.delete_doc("Service Visit", visit, force=True)
		replies = frappe.get_all(
			"Raven Message", filters={"linked_message": first, "is_reply": 1}, pluck="text"
		)
		self.assertEqual(len(replies), 1)
		self.assertIn("is closed: the visit was cancelled", replies[0])

	def test_set_up_twice_makes_one_channel(self):
		visit_change_raven.set_up()
		self.assertEqual(
			frappe.db.count("Raven Channel", {"channel_name": "skip-and-reschedule-requests"}), 1
		)

	def test_without_raven_the_skip_still_works_and_nothing_is_posted(self):
		with patch.object(visit_change_raven, "is_raven_installed", return_value=False):
			visit = self.skip_a_visit()
		self.assertEqual(self.messages(visit), [])
		self.assertEqual(frappe.db.get_value("Service Visit", visit, "status"), "Skipped")
		self.assertTrue(frappe.db.exists("ToDo", {"reference_name": visit, "allocated_to": STAFF}))
