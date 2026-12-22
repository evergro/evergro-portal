"""Visits are held while the Service Paused tag is on the customer and the switch is on (spec 069)."""

from unittest.mock import patch

import frappe
from frappe.desk.doctype.tag.tag import add_tag, remove_tag
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.api import portal as portal_api
from portal.evergro.report.visits_on_hold.visits_on_hold import execute
from portal.permissions import get_service_visit_conditions
from portal.services import billing_events, notification_events, visit_hold
from portal.tests.payment_utils import make_invoice, pay_invoice
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_visit

EMAIL = "hold-customer@example.com"
TAG = "Service Paused"
RULE = "portal.services.visit_hold.service_pause.get_customers_to_pause"
QUEUE = "portal.services.visit_hold.frappe.enqueue"


def set_switch(value: int) -> None:
	# Stored directly, so this runs on a site that has not migrated the new field
	frappe.db.set_single_value(visit_hold.SETTINGS, visit_hold.SWITCH, value)


def listed_visits(customer: str) -> list[str]:
	"""What the Desk list shows: get_list applies the permission query."""
	return frappe.get_list("Service Visit", filters={"customer": customer}, pluck="name", order_by="name")


class TestVisitHold(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login(EMAIL, "Hold Customer")
		cls.address = make_address(cls.customer, "7 Hold Lane")
		cls.second = make_address(cls.customer, "8 Hold Lane")

	def setUp(self):
		set_switch(1)
		self.tag(False)
		frappe.db.delete("Service Visit", {"customer": self.customer})
		frappe.db.delete("Notification Log", {"for_user": EMAIL})

	def tearDown(self):
		frappe.set_user("Administrator")
		set_switch(0)

	def tag(self, is_tagged: bool) -> None:
		(add_tag if is_tagged else remove_tag)(TAG, "Customer", self.customer)

	def visit(self, days: int, address: str | None = None, **values) -> str:
		day = add_days(nowdate(), days)
		return make_visit(self.customer, address or self.address, scheduled_date=day, **values).name

	def kinds(self) -> list[str]:
		return frappe.get_all("Notification Log", filters={"for_user": EMAIL}, pluck="subject")

	def test_held_visits_of_both_properties_are_off_the_staff_list(self):
		past, today = self.visit(-2), self.visit(0)
		other = self.visit(3, self.second)
		done = self.visit(1, status="Completed")
		self.tag(True)
		self.assertEqual(listed_visits(self.customer), sorted([past, done]))
		self.tag(False)
		self.assertEqual(listed_visits(self.customer), sorted([past, today, other, done]))

	def test_an_opened_held_visit_says_so(self):
		name = self.visit(1)

		def is_on_hold() -> bool:
			visit = frappe.get_doc("Service Visit", name)
			visit.run_method("onload")
			return visit.get_onload("is_on_hold")

		self.assertFalse(is_on_hold())
		self.tag(True)
		self.assertTrue(is_on_hold())

	def test_the_switch_off_holds_nothing(self):
		set_switch(0)
		name = self.visit(1)
		self.tag(True)
		self.assertEqual(listed_visits(self.customer), [name])
		self.assertEqual(get_service_visit_conditions("Administrator"), "")
		frappe.set_user(EMAIL)
		self.assertIsNone(portal_api.get_visit(name)["hold"])
		self.assertFalse(portal_api.get_home()["isOnHold"])

	def test_no_reminder_for_a_held_visit(self):
		self.visit(1)
		self.tag(True)
		frappe.db.delete("Notification Log", {"for_user": EMAIL})
		notification_events.send_visit_reminders()
		self.assertNotIn("Visit tomorrow", self.kinds())
		self.tag(False)
		notification_events.send_visit_reminders()
		self.assertIn("Visit tomorrow", self.kinds())

	def test_the_customer_sees_on_hold_and_cannot_change_the_visit(self):
		name = self.visit(5)
		self.tag(True)
		frappe.set_user(EMAIL)
		visit = portal_api.get_visit(name)
		self.assertEqual((visit["hold"], visit["canSkip"], visit["canReschedule"]), ("active", False, False))
		self.assertTrue(portal_api.get_home()["isOnHold"])
		with self.assertRaises(visit_hold.VisitOnHold):
			portal_api.skip_visit(name)
		with self.assertRaises(visit_hold.VisitOnHold):
			portal_api.request_reschedule(name, add_days(nowdate(), 6))

	def test_a_day_that_passes_on_hold_stays_upcoming_and_marked(self):
		self.tag(True)
		tagged = {"document_type": "Customer", "document_name": self.customer, "tag": TAG}
		frappe.db.set_value("Tag Link", tagged, "creation", add_days(nowdate(), -3))
		before, during, later = self.visit(-5), self.visit(-1), self.visit(4)
		visit_hold.record_passed_holds()
		visit_hold.record_passed_holds()
		marks = {"subject": visit_hold.MARK_SUBJECT, "reference_name": ["in", [before, during, later]]}
		self.assertEqual(frappe.get_all("Comment", filters=marks, pluck="reference_name"), [during])
		self.tag(False)
		frappe.set_user(EMAIL)
		self.assertEqual(portal_api.get_visit(during)["hold"], "passed")
		self.assertEqual(portal_api.get_visit(during)["status"], "Upcoming")
		self.assertIsNone(portal_api.get_visit(later)["hold"])

	def payment(self) -> frappe._dict:
		return frappe._dict(
			payment_type="Receive",
			party_type="Customer",
			party=self.customer,
			references=[frappe._dict(reference_doctype="Sales Invoice")],
		)

	def test_a_payment_of_a_held_customer_queues_the_release(self):
		with patch(QUEUE) as enqueue:
			visit_hold.release_after_payment(self.payment())
			enqueue.assert_not_called()
			self.tag(True)
			visit_hold.release_after_payment(self.payment())
			set_switch(0)
			visit_hold.release_after_payment(self.payment())
		self.assertEqual(enqueue.call_count, 1)

	def test_release_follows_the_rule_of_frappe_paystack(self):
		self.tag(True)
		with patch(RULE, return_value={self.customer}):
			visit_hold.release(self.customer)
		self.assertTrue(visit_hold.is_held(self.customer))
		with patch(RULE, return_value=None):
			visit_hold.release(self.customer)
		self.assertTrue(visit_hold.is_held(self.customer))
		frappe.set_user(EMAIL)
		with patch(RULE, return_value=set()):
			visit_hold.release(self.customer)
		self.assertEqual(frappe.session.user, EMAIL)
		self.assertFalse(visit_hold.is_held(self.customer))

	def test_paying_the_overdue_invoice_ends_the_hold(self):
		"""The whole of frappe_paystack's rule, with only its company settings stubbed: 14 days."""
		rule = "frappe_paystack.utils.service_pause"
		company = frappe.defaults.get_global_default("company")
		with (
			patch(f"{rule}.get_reminder_companies", return_value=[company]),
			patch(f"{rule}.get_reminder_settings", return_value=frappe._dict(service_pause_days=14)),
		):
			invoice = make_invoice(self.customer, days_ago=30)
			self.tag(True)
			pay_invoice(invoice, amount=100)
			visit_hold.release(self.customer)
			self.assertTrue(visit_hold.is_held(self.customer))
			payment = frappe.get_doc("Payment Entry", pay_invoice(invoice))
			with patch(QUEUE) as enqueue:
				visit_hold.release_after_payment(payment)
			visit_hold.release(enqueue.call_args.kwargs["customer"])
		self.assertFalse(visit_hold.is_held(self.customer))

	def test_the_message_claims_a_hold_only_when_there_is_one(self):
		for switch, subject in ((0, "Payment overdue"), (1, "Visits on hold")):
			set_switch(switch)
			self.tag(False)
			frappe.db.delete("Notification Log", {"for_user": EMAIL})
			self.tag(True)
			link = frappe._dict(name=f"TL-{switch}", tag=TAG, document_type="Customer")
			billing_events.send_service_paused(link.update(document_name=self.customer))
			self.assertIn(subject, self.kinds())

	def test_the_report_names_who_would_be_held_while_the_switch_is_off(self):
		set_switch(0)
		name = self.visit(2)
		self.tag(True)
		_columns, rows, message = execute()
		row = next(row for row in rows if row["customer"] == self.customer)
		self.assertEqual(row["upcoming_visits"], 1)
		self.assertIn("off", message)
		self.assertIn(name, listed_visits(self.customer))
