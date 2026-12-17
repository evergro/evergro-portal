"""The journey messages wired to their events (spec 061 lane 5a): welcome, enquiry received, waitlist joined."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal import hooks
from portal.services import welcome_email
from portal.tests.utils import make_customer_with_login

WELCOME_SUBJECT = "Welcome to Evergro"


def get_welcomes(customer: str) -> list[str]:
	return frappe.get_all(
		"Communication",
		filters={"reference_doctype": "Customer", "reference_name": customer, "subject": WELCOME_SUBJECT},
		pluck="content",
	)


def get_whatsapp_comments(doctype: str, name: str) -> list[str]:
	return frappe.get_all(
		"Comment",
		filters={"reference_doctype": doctype, "reference_name": name, "subject": "WhatsApp dry run"},
		pluck="content",
	)


class TestWelcome(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.customer = make_customer_with_login("welcome-wired@example.com", "Welcome Wired")
		frappe.db.set_value("Customer", self.customer, "mobile_no", "0821234567")
		frappe.db.set_value("Customer", self.customer, "custom_billing_day", "5")

	def send(self, has_plan=True, has_card_and_payment=True) -> bool:
		with (
			patch.object(welcome_email, "has_plan", return_value=has_plan),
			patch.object(welcome_email, "has_card_and_payment", return_value=has_card_and_payment),
		):
			return welcome_email.send_welcome_to_customer(self.customer)

	def test_it_is_sent_once_after_the_card_and_the_payment(self):
		self.assertTrue(self.send())
		self.assertFalse(self.send())
		(content,) = get_welcomes(self.customer)
		self.assertIn("on the 5th", content)
		self.assertIn("/refer/", content)
		self.assertEqual(len(get_whatsapp_comments("Customer", self.customer)), 1)

	def test_it_waits_for_the_card_and_the_payment_and_for_a_plan(self):
		self.assertFalse(self.send(has_card_and_payment=False))
		self.assertFalse(self.send(has_plan=False))
		self.assertEqual(get_welcomes(self.customer), [])

	def test_a_customer_without_a_login_gets_nothing(self):
		frappe.db.delete("Portal User", {"parent": self.customer})
		self.assertFalse(self.send())

	def test_a_failing_welcome_is_logged_and_does_not_stop_the_payment(self):
		with patch.object(welcome_email, "send_welcome_to_customer", side_effect=RuntimeError("mail down")):
			welcome_email.send_without_blocking(self.customer)
		self.assertTrue(frappe.db.exists("Error Log", {"method": "Welcome failed"}))

	def test_a_card_and_a_payment_each_trigger_it(self):
		events = hooks.doc_events
		self.assertIn(
			"portal.services.welcome_email.welcome_after_card",
			events["Paystack Customer Authorization"]["after_insert"],
		)
		self.assertIn(
			"portal.services.welcome_email.welcome_after_payment", events["Payment Entry"]["on_submit"]
		)
