"""A customer is never told a visit is still to come when its day has passed or the crew is there (spec 072)."""

from unittest.mock import patch

import frappe
import pytz
from frappe.desk.doctype.tag.tag import add_tag, remove_tag
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, get_datetime, get_system_timezone, nowdate
from frappe.utils.data import convert_utc_to_timezone

from portal.api import portal as portal_api
from portal.services import visit_hold, visit_progress
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_visit

EMAIL = "progress-customer@example.com"
TAG = "Service Paused"


def at_utc(moment: str):
	"""The clock reads this UTC moment, converted to the site's zone as Frappe does."""
	instant = pytz.utc.localize(get_datetime(moment))
	return patch(
		"frappe.utils.data.convert_utc_to_system_timezone",
		lambda now: convert_utc_to_timezone(instant, get_system_timezone()),
	)


def set_switch(value: int) -> None:
	frappe.db.set_single_value(visit_hold.SETTINGS, visit_hold.SWITCH, value)


class TestVisitProgress(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login(EMAIL, "Progress Customer")
		cls.address = make_address(cls.customer, "4 Progress Road")

	def setUp(self):
		set_switch(0)
		remove_tag(TAG, "Customer", self.customer)
		frappe.db.delete("Service Visit", {"customer": self.customer})

	def tearDown(self):
		frappe.set_user("Administrator")
		set_switch(0)

	def visit(self, days: int, **values) -> str:
		day = add_days(nowdate(), days)
		return make_visit(self.customer, self.address, scheduled_date=day, **values).name

	def seen(self, name: str) -> dict:
		frappe.set_user(EMAIL)
		try:
			return portal_api.get_visit(name)
		finally:
			frappe.set_user("Administrator")

	def as_customer(self, method, **values):
		frappe.set_user(EMAIL)
		try:
			return method(**values)
		finally:
			frappe.set_user("Administrator")

	def test_a_past_visit_is_being_confirmed_and_keeps_its_status(self):
		visit = self.seen(self.visit(-1))
		self.assertEqual(
			(visit["progress"], visit["isAhead"], visit["status"]), ("confirming", False, "Upcoming")
		)

	def test_today_and_later_are_upcoming_until_the_crew_arrives(self):
		for days in (0, 3):
			with self.subTest(days=days):
				visit = self.seen(self.visit(days))
				self.assertEqual((visit["progress"], visit["isAhead"]), (None, True))

	def test_an_arrival_today_is_told_and_locks_the_visit(self):
		# A window later than now, so only the arrival stops Skip
		name = self.visit(0, arrival_time="00:01", window_start="23:58", window_end="23:59")
		visit = self.seen(name)
		self.assertEqual((visit["progress"], visit["arrival"], visit["canSkip"]), ("arrived", "00:01", False))

	def test_finished_today_but_not_closed_is_being_confirmed(self):
		visit = self.seen(self.visit(0, arrival_time="08:00", finish_time="09:00"))
		self.assertEqual((visit["progress"], visit["isAhead"]), ("confirming", False))

	def test_a_closed_visit_has_no_progress(self):
		self.assertIsNone(self.seen(self.visit(-1, status="Completed"))["progress"])

	def test_an_unclosed_visit_is_never_next_or_on_top(self):
		past = self.visit(-2)
		finished = self.visit(0, arrival_time="08:00", finish_time="09:00")
		done = self.visit(-9, status="Completed")
		later, sooner = self.visit(14), self.visit(7)
		home = self.as_customer(portal_api.get_home)
		self.assertEqual(home["nextVisit"]["id"], sooner)
		ids = [visit["id"] for visit in self.as_customer(portal_api.get_visits)]
		self.assertEqual(ids, [sooner, later, finished, past, done])
		self.assertEqual(self.as_customer(portal_api.get_schedule_options)["defaultVisitId"], sooner)

	def test_with_only_old_visits_there_is_no_next_visit(self):
		self.visit(-2)
		self.assertIsNone(self.as_customer(portal_api.get_home)["nextVisit"])

	def test_hold_words_come_before_confirming_and_arrival_before_hold(self):
		set_switch(1)
		before_hold = self.visit(-6)
		add_tag(TAG, "Customer", self.customer)
		during, today = self.visit(0), self.visit(0, arrival_time="08:00")
		self.assertEqual(self.seen(during)["hold"], "active")
		self.assertEqual((self.seen(today)["hold"], self.seen(today)["progress"]), (None, "arrived"))
		# A day from before the hold started was not held
		self.assertIsNone(self.seen(before_hold)["hold"])
		self.assertEqual(self.seen(before_hold)["progress"], "confirming")
		visit_hold.mark_passed(self.customer, nowdate())
		self.assertFalse(visit_hold.is_marked(today))

	def test_midnight_follows_the_site_time_zone(self):
		# 00:30 on 6 January in Johannesburg is still 5 January in UTC
		name = make_visit(self.customer, self.address, scheduled_date="2027-01-05").name
		visit = frappe.get_doc("Service Visit", name)
		with at_utc("2027-01-05 21:30:00"):
			self.assertIsNone(visit_progress.get_progress(visit))
		with at_utc("2027-01-05 22:30:00"):
			self.assertEqual(visit_progress.get_progress(visit), "confirming")
