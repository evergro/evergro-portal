"""The journey messages wired to their events (spec 061 lane 5a): welcome, enquiry received, waitlist joined."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal import hooks
from portal.services import contact_form, lead_messages, welcome_email
from portal.tests.lead_notes import remove_leads
from portal.tests.test_offer_waitlist import WaitlistCase
from portal.tests.utils import make_customer_with_login
from portal.tests.whatsapp_utils import allow_marketing

WELCOME_SUBJECT = "Welcome to Evergro Landscapers"
ENQUIRY = ("like", "Evergro Landscapers: we have your request,%")
WAITLIST = ("like", "Evergro Landscapers: you are on our waitlist,%")


def get_welcomes(customer: str) -> list[str]:
	return frappe.get_all(
		"Communication",
		filters={"reference_doctype": "Customer", "reference_name": customer, "subject": WELCOME_SUBJECT},
		pluck="content",
	)


def get_whatsapp_comments(doctype: str, name: str) -> list[str]:
	"""The texts of the Notification Logs that carry a WhatsApp for the record."""
	return frappe.get_all(
		"Notification Log",
		filters={"document_type": doctype, "document_name": name, "custom_whatsapp_to": ["is", "set"]},
		pluck="custom_whatsapp_text",
	)


class TestWelcome(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.customer = make_customer_with_login("welcome-wired@example.com", "Welcome Wired")
		frappe.db.set_value("Customer", self.customer, "mobile_no", "0821234567")
		frappe.db.set_value("Customer", self.customer, "custom_billing_day", "5")

	def send(self, has_plan=True, has_card_and_payment=True, first_plan="2026-12-21 09:00:00") -> bool:
		frappe.db.set_single_value("Evergro Portal Settings", "welcome_from_date", "2026-12-21")
		with (
			patch.object(welcome_email, "get_first_plan_date", return_value=first_plan),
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

	def test_a_customer_from_before_the_cut_off_never_gets_it(self):
		self.assertFalse(self.send(first_plan="2026-12-20 23:59:59"))
		self.assertEqual(get_welcomes(self.customer), [])

	def test_without_a_cut_off_date_nobody_is_welcomed(self):
		frappe.db.set_single_value("Evergro Portal Settings", "welcome_from_date", None)
		with patch.object(welcome_email, "get_first_plan_date", return_value="2026-12-21 09:00:00"):
			self.assertFalse(welcome_email.is_new_customer(self.customer))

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


def switch(name: str, enabled: int) -> None:
	frappe.db.set_value("Notification", name, "enabled", enabled)
	frappe.cache.delete_key("notifications")


def get_emails(lead: str, subject: tuple) -> list[str]:
	return frappe.get_all(
		"Communication",
		filters={"reference_doctype": "Lead", "reference_name": lead, "subject": subject},
		pluck="content",
	)


class TestEnquiryReceived(WaitlistCase):
	def setUp(self):
		super().setUp()
		switch("Enquiry Received", 1)
		frappe.set_user("Administrator")

	def tearDown(self):
		switch("Enquiry Received", 0)
		super().tearDown()

	def test_the_contact_form_gets_one_thank_you_by_email(self):
		details = {
			"name": "Thandi Enquiry",
			"phone": "0821234567",
			"email": "thandi-enquiry@example.com",
			"message": "Do you cut in Linden?",
			"consent": 1,
		}
		contact_form.submit_message(details)
		lead = frappe.db.get_value("Lead", {"email_id": details["email"]})
		(content,) = get_emails(lead, ENQUIRY)
		self.assertIn("Thandi", content)
		remove_leads({"name": lead})

	def test_a_lead_without_an_email_gets_no_error(self):
		lead = frappe.get_doc(
			{"doctype": "Lead", "first_name": "No", "last_name": "Email", "mobile_no": "0821234568"}
		).insert(ignore_permissions=True)
		lead_messages.send_enquiry_received(lead.name)
		remove_leads({"name": lead.name})


class TestWaitlistJoined(WaitlistCase):
	def setUp(self):
		super().setUp()
		allow_marketing(self)
		switch("Waitlist Joined", 1)
		switch("Enquiry Received", 1)
		frappe.db.set_single_value("Evergro Portal Settings", "waitlist_demand_threshold", 8)

	def tearDown(self):
		switch("Waitlist Joined", 0)
		switch("Enquiry Received", 0)
		super().tearDown()

	def test_joining_sends_the_count_the_referral_link_and_the_whatsapp_once(self):
		self.submit()
		lead = self.get_lead().name
		(content,) = get_emails(lead, WAITLIST)
		self.assertIn("1 of 8", content)
		self.assertIn("Rosebank", content)
		self.assertIn("/offer/", content)
		self.assertEqual(len(get_whatsapp_comments("Lead", lead)), 1)
		self.assertEqual(get_emails(lead, ENQUIRY), [])

	def test_asking_again_sends_nothing_more(self):
		self.submit()
		self.clear_rate_limit()
		self.submit()
		lead = self.get_lead().name
		self.assertEqual(len(get_emails(lead, WAITLIST)), 1)
		self.assertEqual(len(get_whatsapp_comments("Lead", lead)), 1)

	def test_the_count_and_the_target_follow_the_settings(self):
		frappe.db.set_single_value("Evergro Portal Settings", "waitlist_demand_threshold", 5)
		self.submit()
		(content,) = get_emails(self.get_lead().name, WAITLIST)
		self.assertIn("1 of 5", content)

	def test_a_failing_send_never_undoes_the_request(self):
		with patch.object(lead_messages.waitlist, "get_neighbour_progress", side_effect=RuntimeError("x")):
			self.assertEqual(self.submit()["outcome"], "waitlist")
		self.assertTrue(frappe.db.exists("Lead", {"email_id": self.get_lead().email_id}))
