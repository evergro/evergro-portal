"""The "also tell this person about visits" contact on a plan (spec 061 Decision 20)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import customer_notifications, plan_contact, whatsapp
from portal.tests.plan_utils import SERVICE_VISIT, make_running_plan
from portal.tests.utils import make_customer_with_login

EMAIL = "also-notify@example.com"
SETTINGS = "Evergro Portal Settings"
FRIEND = "082 555 0111"


class TestPlanContact(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value(SETTINGS, {"service_visit_weeks_ahead": 4, "whatsapp_enabled": 0})
		self.customer, self.address, self.name = make_running_plan(EMAIL, "1 Also Notify Road")
		frappe.db.set_value("Customer", self.customer, "mobile_no", "083 555 0222")
		self.visit = frappe.get_all(SERVICE_VISIT, {"subscription": self.name}, pluck="name")[0]

	def tearDown(self):
		frappe.db.delete("Comment", {"reference_doctype": SERVICE_VISIT, "reference_name": self.visit})

	def save(self, name="Thandi Dlamini", phone=FRIEND, is_agreed=True):
		return plan_contact.save(self.name, self.customer, name, phone, is_agreed)

	def get_dry_runs(self) -> list[str]:
		return frappe.get_all(
			"Comment",
			{"reference_name": self.visit, "subject": whatsapp.DRY_RUN},
			pluck="content",
			order_by="creation asc",
		)

	def tell(self, kind="Visit Tomorrow", values=None):
		customer_notifications.notify(
			self.customer,
			kind,
			"Visit",
			"Body",
			"/portal/schedule",
			(SERVICE_VISIT, self.visit),
			is_once=False,
			whatsapp_values={"date": "Tuesday", "time_window": "morning", **(values or {})},
		)

	def test_the_contact_is_saved_and_shown_and_can_be_removed(self):
		self.assertEqual(self.save(), {"name": "Thandi Dlamini", "phone": FRIEND, "isAgreed": True})
		self.assertIsNone(self.save("", ""))
		self.assertFalse(frappe.db.get_value("Subscription", self.name, "custom_also_notify_phone"))

	def test_a_name_a_real_number_and_the_agreement_are_needed(self):
		for values in (("", FRIEND, True), ("Thandi", "123", True), ("Thandi", FRIEND, False)):
			with self.assertRaises(plan_contact.ContactNotValid):
				self.save(*values)

	def test_another_customers_plan_is_not_found(self):
		other = make_customer_with_login("also-notify-other@example.com", "Also Notify Other")
		with self.assertRaises(frappe.DoesNotExistError):
			plan_contact.save(self.name, other, "Thandi", FRIEND, True)

	def test_a_visit_message_goes_to_the_customer_and_to_the_contact(self):
		self.save()
		self.tell()
		self.assertEqual(len(self.get_dry_runs()), 2)

	def test_without_a_contact_only_the_customer_is_told(self):
		self.tell()
		self.assertEqual(len(self.get_dry_runs()), 1)

	def test_the_contact_gets_visit_messages_only(self):
		self.save()
		for kind in ("Invoice Issued", "Payment Failed", "Plan Changed", "Visit Credit"):
			self.assertNotIn(kind, plan_contact.VISIT_KINDS)

	def test_the_contact_is_greeted_by_their_own_name_and_gets_no_review_link(self):
		self.save()
		with patch.object(whatsapp, "send_template", return_value="dry_run") as send:
			self.tell("Visit Done", {"review_link": "https://g.page/r/x"})
		calls = {call.kwargs.get("contact"): call for call in send.call_args_list}
		friend = calls[self.name]
		self.assertEqual(friend.args[2]["first_name"], "Thandi")
		self.assertNotIn("review_link", friend.args[2])
		self.assertEqual(friend.args[1], "visit_done")

	def test_a_contact_that_was_not_confirmed_gets_nothing(self):
		self.save()
		frappe.db.set_value("Subscription", self.name, "custom_also_notify_agreed", 0)
		self.tell()
		self.assertEqual(len(self.get_dry_runs()), 1)
