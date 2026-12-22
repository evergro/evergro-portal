"""A visit's date never changes: moving it marks it Rescheduled and makes an identical visit (spec 056)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate

from portal.api import staff as staff_api
from portal.services import visit_changes
from portal.tests.test_visit_changes import STAFF, make_staff
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import (
	make_address,
	make_employee,
	make_plan,
	make_service_item,
	make_subscription,
	make_visit,
)

ITEM = "Move Test Lawn"


class TestVisitMoves(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("visit-moves@example.com", "Visit Moves Customer")
		cls.address = make_address(cls.customer, "5 Move Street")
		make_staff(STAFF)
		make_service_item(ITEM, target_rate=200)
		cls.subscription = make_subscription(cls.customer, make_plan("Move test weekly", ITEM, 800, 4))

	def make_full_visit(self):
		return make_visit(
			self.customer,
			self.address,
			scheduled_date=add_days(getdate(), 10),
			subscription=self.subscription,
			window_start="09:00",
			window_end="11:00",
			notes="Gate code 1234",
			team_note="Bring the long hose",
			crew=[{"employee": make_employee("Moves Crew")}],
			tasks=[{"task": "Mowing and edging"}, {"task": "Green waste removal"}],
			arrival_time="09:10",
			summary="Started early",
		)

	def test_the_date_of_a_saved_visit_cannot_change(self):
		visit = self.make_full_visit()
		visit.scheduled_date = add_days(visit.scheduled_date, 1)
		with self.assertRaises(frappe.ValidationError):
			visit.save(ignore_permissions=True)

	def test_a_move_marks_the_original_and_copies_everything_but_the_outcome(self):
		visit = self.make_full_visit()
		new_date = add_days(getdate(), 12)
		new = frappe.get_doc("Service Visit", visit_changes.move_visit(visit, new_date, "Rain").name)
		original = frappe.get_doc("Service Visit", visit.name)
		self.assertEqual(
			(original.status, original.rescheduled_to, original.reason), ("Rescheduled", new.name, "Rain")
		)
		self.assertEqual(original.scheduled_date, visit.scheduled_date)
		self.assertEqual((new.status, getdate(new.scheduled_date)), ("Upcoming", new_date))
		for field in (
			"customer",
			"address",
			"subscription",
			"service",
			"notes",
			"team_note",
			"visit_revenue",
			"target_rate",
			"budgeted_hours",
		):
			self.assertEqual(new.get(field), original.get(field), field)
		self.assertEqual(str(new.window_start), "9:00:00")
		self.assertEqual([row.employee for row in new.crew], [row.employee for row in original.crew])
		self.assertEqual([row.task for row in new.tasks], ["Mowing and edging", "Green waste removal"])
		self.assertFalse(new.arrival_time or new.summary or new.reason)

	def test_only_an_upcoming_visit_moves(self):
		visit = self.make_full_visit()
		visit.update({"status": "Completed"}).save(ignore_permissions=True)
		with self.assertRaises(frappe.ValidationError):
			visit_changes.move_visit(visit, add_days(getdate(), 12), "Late")

	def test_staff_reschedule_needs_staff_and_a_reason(self):
		visit = self.make_full_visit()
		frappe.set_user("visit-moves@example.com")
		with self.assertRaises(frappe.PermissionError):
			staff_api.reschedule_visit(visit.name, str(add_days(getdate(), 12)), "Rain")
		frappe.set_user(STAFF)
		for reason in (" ", "Because"):
			with self.assertRaises(frappe.ValidationError):
				staff_api.reschedule_visit(visit.name, str(add_days(getdate(), 12)), reason)
		new = staff_api.reschedule_visit(visit.name, str(add_days(getdate(), 12)), "Rain")
		frappe.set_user("Administrator")
		self.assertEqual(frappe.db.get_value("Service Visit", visit.name, "rescheduled_to"), new)

	def test_a_staff_move_tells_the_customer_the_new_date_and_the_reason(self):
		visit = self.make_full_visit()
		frappe.set_user(STAFF)
		new = staff_api.reschedule_visit(visit.name, str(add_days(getdate(), 12)), "Breakdown")
		frappe.set_user("Administrator")
		log = frappe.get_last_doc(
			"Notification Log",
			{"type": "Visit Moved", "document_name": new, "for_user": "visit-moves@example.com"},
		)
		self.assertIn("Reason: breakdown.", log.email_content)
		self.assertIn(add_days(getdate(), 12).strftime("%-d %B"), log.email_content)

	def test_a_visit_with_activity_cannot_be_deleted(self):
		for values in (
			{"status": "Skipped", "reason": "Away"},
			{"status": "Completed"},
			{"arrival_time": "09:10"},
			{"before_photo": "/files/before.jpg"},
			{"customer_request": "Reschedule requested", "requested_date": add_days(getdate(), 20)},
		):
			visit = self.make_full_visit()
			visit.update({"arrival_time": None, "summary": None, **values}).save(ignore_permissions=True)
			with self.assertRaises(frappe.ValidationError, msg=str(values)):
				frappe.delete_doc("Service Visit", visit.name, force=True)

	def test_the_visit_a_move_made_cannot_be_deleted_but_a_new_untouched_one_can(self):
		original = self.make_full_visit()
		new = visit_changes.move_visit(original, add_days(getdate(), 12), "Rain")
		with self.assertRaises(frappe.ValidationError):
			frappe.delete_doc("Service Visit", new.name, force=True)
		fresh = make_visit(self.customer, self.address, scheduled_date=add_days(getdate(), 30))
		frappe.delete_doc("Service Visit", fresh.name, force=True)
		self.assertFalse(frappe.db.exists("Service Visit", fresh.name))
