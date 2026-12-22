"""The Google review ask in the receipt and the visit-done message (spec 061 brief item 13)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days

from portal.services import notifications, review_ask
from portal.services.whatsapp import consent, records
from portal.tests import payment_utils
from portal.tests.payment_utils import pay_invoice
from portal.tests.test_customer_messages import switch
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_visit

URL = "https://g.page/r/evergro-test/review"
SETTINGS = "Evergro Portal Settings"


def make_invoice(customer: str, days_ago: int, due_in: int) -> str:
	"""The shared helper, with the site's default payment terms switched off, so the test's own due date holds."""
	original = frappe.get_doc

	def without_default_terms(*args, **kwargs):
		document = original(*args, **kwargs)
		if getattr(document, "doctype", None) == "Sales Invoice":
			document.ignore_default_payment_terms_template = 1
			document.payment_terms_template = ""
		return document

	with patch.object(frappe, "get_doc", side_effect=without_default_terms):
		return payment_utils.make_invoice(customer, days_ago=days_ago, due_in=due_in)


class ReviewAskCase(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.email = f"review-{frappe.generate_hash(length=6)}@example.com"
		self.customer = make_customer_with_login(self.email, "Review Customer")
		notifications.save_settings(self.customer, "email", {"promotions": True})
		notifications.save_settings(self.customer, "whatsapp", {"promotions": True})
		frappe.db.set_value("Customer", self.customer, "mobile_no", "0821234567")
		self.company = frappe.defaults.get_global_default("company")
		self.old_url = frappe.db.get_value("Company", self.company, "custom_google_review_url")
		frappe.db.set_value("Company", self.company, "custom_google_review_url", URL)

	def tearDown(self):
		frappe.db.set_value("Company", self.company, "custom_google_review_url", self.old_url)

	def ask(self, name: str, channel: str = "Email", payment: str | None = None):
		return review_ask.get_review_link(self.customer, channel, ("Service Visit", name), payment)


class TestReviewAskRules(ReviewAskCase):
	def test_a_customer_who_allows_promotions_gets_the_link(self):
		self.assertEqual(self.ask("V1"), URL)

	def test_both_channels_of_one_event_share_one_ask(self):
		self.assertEqual(self.ask("V1", "Email"), URL)
		self.assertEqual(self.ask("V1", "WhatsApp"), URL)
		self.assertEqual(
			frappe.db.count("Comment", {"reference_name": self.customer, "content": ["like", "Review ask%"]}),
			1,
		)

	def test_a_second_event_inside_90_days_gets_nothing(self):
		self.assertEqual(self.ask("V1"), URL)
		self.assertIsNone(self.ask("V2"))

	def test_after_the_days_have_passed_the_customer_is_asked_again(self):
		self.ask("V1")
		frappe.db.set_value(
			"Comment",
			{"reference_name": self.customer, "content": ["like", "Review ask%"]},
			"creation",
			add_days(frappe.utils.now_datetime(), -91),
		)
		self.assertEqual(self.ask("V2"), URL)

	def test_no_link_set_sends_nothing(self):
		frappe.db.set_value("Company", self.company, "custom_google_review_url", "")
		self.assertIsNone(self.ask("V1"))
		self.assertEqual(review_ask.get_review_ask(self.customer, "Service Visit", "V1"), "")

	def test_a_customer_who_does_not_allow_promotions_gets_nothing(self):
		notifications.save_settings(self.customer, "email", {"promotions": False})
		self.assertIsNone(self.ask("V1", "Email"))
		# The other channel is judged by its own switch, and a refusal records no ask
		self.assertEqual(self.ask("V1", "WhatsApp"), URL)

	def test_the_email_part_is_one_button(self):
		html = review_ask.get_review_ask(self.customer, "Service Visit", "V1")
		self.assertIn(URL, html)
		self.assertEqual(html.count("<a "), 1)

	def test_the_user_name_finds_the_customer(self):
		self.assertEqual(review_ask.get_review_ask(self.email, "Service Visit", "V1").count(URL), 1)


class TestReviewAskAfterPaymentTrouble(ReviewAskCase):
	def test_an_overdue_invoice_stops_the_ask(self):
		make_invoice(self.customer, days_ago=30, due_in=7)
		self.assertIsNone(self.ask("V1"))

	def test_a_failed_payment_stops_the_ask_until_the_next_payment(self):
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"for_user": self.email,
				"type": "Payment Failed",
				"subject": "Payment failed",
			}
		).insert(ignore_permissions=True)
		self.assertIsNone(self.ask("V1"))
		invoice = make_invoice(self.customer, days_ago=0, due_in=7)
		pay_invoice(invoice)
		self.assertEqual(self.ask("V2"), URL)

	def test_a_receipt_for_a_late_payment_gets_no_ask(self):
		invoice = make_invoice(self.customer, days_ago=20, due_in=7)
		payment = pay_invoice(invoice)
		self.assertIsNone(
			review_ask.get_review_link(self.customer, "Email", ("Payment Entry", payment), payment)
		)

	def test_a_receipt_for_an_on_time_payment_gets_the_ask(self):
		invoice = make_invoice(self.customer, days_ago=2, due_in=7)
		payment = pay_invoice(invoice)
		self.assertEqual(
			review_ask.get_review_link(self.customer, "Email", ("Payment Entry", payment), payment), URL
		)


class TestVisitDoneMessages(ReviewAskCase):
	def setUp(self):
		super().setUp()
		self.address = make_address(self.customer, "9 Review Road")
		frappe.db.set_value("Customer", self.customer, "mobile_no", "0821234567")
		switch("Visit Done", 1)

	def tearDown(self):
		switch("Visit Done", 0)
		super().tearDown()

	def finish_visit(self):
		visit = make_visit(self.customer, self.address)
		visit.update({"status": "Completed", "finish_time": "09:40"})
		visit.save(ignore_permissions=True)
		return visit

	def get_emails(self) -> list:
		return frappe.get_all(
			"Communication",
			filters={
				"reference_doctype": "Customer",
				"reference_name": self.customer,
				"subject": ("like", "Evergro Landscapers: your visit on % is done"),
			},
			pluck="content",
			order_by="creation asc",
		)

	def test_the_first_visit_done_email_has_the_button_and_the_next_has_not(self):
		self.finish_visit()
		self.finish_visit()
		first, second = self.get_emails()
		self.assertIn(URL, first)
		self.assertNotIn(URL, second)

	def test_whatsapp_asks_for_a_review_once_with_its_own_message(self):
		records.make_records()
		frappe.db.set_value("WhatsApp Notification", "Visit Done Review", "disabled", 0)
		self.addCleanup(frappe.db.set_value, "WhatsApp Notification", "Visit Done Review", "disabled", 1)
		with (
			patch.object(consent, "has_stop_handling", return_value=True),
			patch.object(consent, "has_opted_out", return_value=False),
		):
			first = self.finish_visit()
			second = self.finish_visit()
		logs = frappe.get_all(
			"Notification Log",
			filters={"document_name": ["in", [first.name, second.name]], "custom_whatsapp_to": ["is", "set"]},
			fields=["document_name", "custom_whatsapp_text", "custom_whatsapp_template"],
		)
		by_visit = {row.document_name: row.custom_whatsapp_template for row in logs}
		self.assertEqual(by_visit, {first.name: "visit_done_review", second.name: None})
		# The address is on the template's button, not in the sentence
		self.assertFalse([row for row in logs if URL in row.custom_whatsapp_text])
