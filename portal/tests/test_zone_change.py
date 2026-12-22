"""A property moved to a zone with another weekday: its untouched visits move after the notice, with one email (spec 034
Phase 3)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, nowdate

from portal.services import notifications
from portal.services.route_zones import get_first_zone_day
from portal.services.serializers import get_visit_date_text
from portal.tests.test_route_zones import SQUARE, make_zone
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_plan, make_service_item, make_subscription

SETTINGS = "Evergro Portal Settings"
ITEM = "Zone Change Lawn"


class TestZoneChange(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.email = "zone-change@example.com"
		cls.customer = make_customer_with_login(cls.email, "Zone Change")
		frappe.db.set_value("Customer", cls.customer, "email_id", cls.email)
		make_service_item(ITEM, target_rate=200)
		cls.plan = make_plan("Zone change weekly", ITEM, 800, 4)

	def setUp(self):
		frappe.db.set_single_value(SETTINGS, {"service_visit_weeks_ahead": 4, "zone_change_notice_days": 7})
		suffix = frappe.generate_hash(length=5)
		self.tuesday = make_zone(f"Change Tuesday {suffix}", SQUARE, weekday="Tuesday")
		self.thursday = make_zone(f"Change Thursday {suffix}", SQUARE, weekday="Thursday", is_active=0)
		self.other_tuesday = make_zone(f"Change Tuesday two {suffix}", SQUARE, weekday="Tuesday", is_active=0)
		self.address = make_address(self.customer, line=f"{suffix} Change Road", address_type="Shipping")
		frappe.db.set_value("Address", self.address, "custom_route_zone", self.tuesday)
		self.subscription = make_subscription(self.customer, self.plan, service_address=self.address)
		frappe.db.set_value(
			"Subscription",
			self.subscription,
			{"start_date": nowdate(), "status": "Active", "custom_create_service_visits": 1},
		)
		from portal.services import visit_schedule

		visit_schedule.create_visits_for_subscription(self.subscription)
		notifications.save_settings(self.customer, "email", {"reminders": True})
		frappe.db.delete("Email Queue", {"reference_name": self.address})

	def move_to(self, zone):
		address = frappe.get_doc("Address", self.address)
		address.custom_route_zone = zone
		address.save(ignore_permissions=True)

	def visits(self) -> dict:
		return {
			getdate(row.scheduled_date): row
			for row in frappe.get_all(
				"Service Visit",
				{"subscription": self.subscription},
				["name", "scheduled_date", "status"],
			)
		}

	def emails(self) -> int:
		return frappe.db.count(
			"Email Queue", {"reference_doctype": "Address", "reference_name": self.address}
		)

	def test_tuesday_to_thursday_moves_only_the_visits_after_the_notice_date(self):
		notice = add_days(getdate(), 7)
		before = self.visits()
		self.move_to(self.thursday)
		after = self.visits()
		kept = [day for day in before if day <= notice]
		self.assertTrue(kept)
		for day in kept:
			self.assertEqual(after[day].name, before[day].name)
		moved = [day for day, row in after.items() if day > notice and row.status == "Upcoming"]
		self.assertTrue(moved)
		self.assertTrue(all(day.strftime("%A") == "Thursday" for day in moved))
		# The week of the last kept Tuesday gets no Thursday as well
		self.assertLessEqual(min(moved), add_days(get_first_zone_day("Thursday", add_days(notice, 1)), 7))
		self.assertEqual(self.emails(), 1)
		queued = frappe.get_last_doc("Email Queue", {"reference_name": self.address})
		communication = frappe.get_all(
			"Communication",
			{"reference_doctype": "Address", "reference_name": self.address, "sent_or_received": "Sent"},
			pluck="name",
			order_by="creation desc",
		)
		self.assertEqual(len(communication), 1)
		self.assertEqual(queued.communication, communication[0])
		content = frappe.db.get_value("Communication", communication[0], "content")
		for words in ("Tuesdays", "Thursdays", get_visit_date_text(min(moved))):
			self.assertIn(words, content)

	def test_nothing_is_deleted_the_old_visits_are_rescheduled_to_the_new_ones(self):
		notice = add_days(getdate(), 7)
		before = self.visits()
		self.move_to(self.thursday)
		after = self.visits()
		for day, row in before.items():
			self.assertEqual(after[day].name, row.name)
		old = [row for day, row in before.items() if day > notice]
		self.assertTrue(old)
		for row in old:
			visit = frappe.get_doc("Service Visit", row.name)
			self.assertEqual(visit.status, "Rescheduled")
			self.assertEqual(
				frappe.db.get_value(
					"Service Visit", visit.rescheduled_to, ["status", "scheduled_date"], as_dict=True
				).status,
				"Upcoming",
			)
			self.assertIn("route day", visit.reason)

	def test_the_daily_job_after_a_zone_change_adds_no_second_visit(self):
		from portal.services import visit_schedule

		self.move_to(self.thursday)
		count = len(self.visits())
		visit_schedule.create_visits_for_subscription(self.subscription)
		self.assertEqual(len(self.visits()), count)

	def test_a_visit_with_photos_stays(self):
		late = max(self.visits())
		frappe.db.set_value("Service Visit", self.visits()[late].name, "before_photo", "/files/before.jpg")
		self.move_to(self.thursday)
		self.assertIn(late, self.visits())

	def test_no_email_when_visit_reminders_are_off(self):
		notifications.save_settings(self.customer, "email", {"reminders": False})
		self.move_to(self.thursday)
		self.assertEqual(self.emails(), 0)

	def test_the_same_weekday_moves_nothing_and_sends_nothing(self):
		before = {day: row.name for day, row in self.visits().items()}
		self.move_to(self.other_tuesday)
		self.assertEqual({day: row.name for day, row in self.visits().items()}, before)
		self.assertEqual(self.emails(), 0)

	def test_saving_again_sends_nothing_more(self):
		self.move_to(self.thursday)
		frappe.get_doc("Address", self.address).save(ignore_permissions=True)
		self.assertEqual(self.emails(), 1)
