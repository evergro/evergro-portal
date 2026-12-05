"""What the customer is told, and when (spec 044 Phase 3): each event once, worded with its key fact, and its push
only when the Push setting of its kind allows it. The push service is mocked."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate

from portal.services import notification_events, notifications
from portal.services.serializers import RANGE_DASH, get_visit_date_text
from portal.tests.test_offers import make_campaign
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_visit

EMAIL = "events-customer@example.com"
SEND = "portal.services.push.webpush"


def get_logs(kind: str) -> list:
	return frappe.get_all(
		"Notification Log",
		filters={"for_user": EMAIL, "type": kind},
		fields=["subject", "email_content", "link", "document_name"],
	)


class TestNotificationEvents(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login(EMAIL, "Events Customer")
		cls.address = make_address(cls.customer, "12 Oak Street")

	def setUp(self):
		frappe.db.delete("Notification Log", {"for_user": EMAIL})
		frappe.db.delete("Service Visit", {"customer": self.customer})
		frappe.db.delete("Web Push Subscription", {"user": EMAIL})
		frappe.db.delete("Customer Notification Setting", {"customer": self.customer, "channel": "Push"})

	def subscribe(self, **settings):
		frappe.get_doc(
			{
				"doctype": "Web Push Subscription",
				"user": EMAIL,
				"endpoint": "https://push.example.com/send/events",
				"p256dh": "key",
				"auth": "secret",
			}
		).insert(ignore_permissions=True)
		notifications.save_settings(self.customer, "push", settings)

	def test_visit_tomorrow_once_with_the_date_window_and_address(self):
		visit = make_visit(
			self.customer,
			self.address,
			scheduled_date=add_days(getdate(), 1),
			window_start="08:00",
			window_end="10:00",
		)
		notification_events.send_visit_reminders()
		notification_events.send_visit_reminders()
		logs = get_logs("Visit Tomorrow")
		self.assertEqual(len(logs), 1)
		self.assertEqual(logs[0].subject, "Visit tomorrow")
		self.assertIn("Your garden visit is tomorrow", logs[0].email_content)
		self.assertIn(f"08:00{RANGE_DASH}10:00", logs[0].email_content)
		self.assertIn("12 Oak Street", logs[0].email_content)
		self.assertEqual(logs[0].link, f"/portal/schedule/{visit.name}")

	def test_visit_done_once_with_the_finish_time_and_photos(self):
		visit = make_visit(self.customer, self.address)
		visit.update(
			{
				"status": "Completed",
				"arrival_time": "08:00",
				"finish_time": "09:40",
				"after_photo": "/private/files/after.jpg",
			}
		)
		visit.save(ignore_permissions=True)
		visit.summary = "Edges trimmed"
		visit.save(ignore_permissions=True)
		logs = get_logs("Visit Done")
		self.assertEqual(len(logs), 1)
		self.assertIn("finished at 09:40", logs[0].email_content)
		self.assertIn("photos", logs[0].email_content)

	def test_invoice_issued_with_month_amount_and_due_date(self):
		invoice = frappe._dict(
			name="SINV-EVENTS-1",
			customer=self.customer,
			is_return=0,
			posting_date="2026-12-01",
			due_date="2026-12-08",
			grand_total=1250,
		)
		notification_events.send_invoice_issued(invoice)
		notification_events.send_invoice_issued(invoice)
		logs = get_logs("Invoice Issued")
		self.assertEqual(len(logs), 1)
		self.assertIn("Invoice SINV-EVENTS-1 for", logs[0].email_content)
		self.assertIn("R1\u00a0250,00", logs[0].email_content)
		self.assertIn(get_visit_date_text(getdate("2026-12-08")), logs[0].email_content)

	def test_a_credit_note_tells_nobody(self):
		notification_events.send_invoice_issued(
			frappe._dict(name="SINV-RET", customer=self.customer, is_return=1)
		)
		self.assertEqual(get_logs("Invoice Issued"), [])

	def test_payment_received_only_for_an_invoice_not_the_card_check(self):
		payment = frappe._dict(
			name="PE-EVENTS-1",
			payment_type="Receive",
			party_type="Customer",
			party=self.customer,
			paid_amount=1250,
			references=[frappe._dict(reference_doctype="Sales Invoice")],
		)
		card_check = frappe._dict(payment, name="PE-EVENTS-2", paid_amount=1, references=[])
		notification_events.send_payment_received(payment)
		notification_events.send_payment_received(card_check)
		logs = get_logs("Payment Received")
		self.assertEqual(len(logs), 1)
		self.assertIn("R1\u00a0250,00", logs[0].email_content)

	def test_a_member_offer_only_for_a_customer_who_wants_promotions(self):
		frappe.db.delete("Campaign", {"custom_audience": "Existing clients"})
		campaign = make_campaign(
			None,
			campaign_name=f"Members {frappe.generate_hash(length=5)}",
			custom_audience="Existing clients",
			custom_headline="Free fertiliser",
		)
		clients = "portal.services.notification_events.get_existing_clients"
		with patch(clients, return_value=[self.customer]):
			notifications.save_settings(self.customer, "email", {"promotions": False})
			notification_events.send_member_offers()
			self.assertEqual(get_logs("Member Offer"), [])
			notifications.save_settings(self.customer, "email", {"promotions": True})
			notification_events.send_member_offers()
			notification_events.send_member_offers()
		logs = get_logs("Member Offer")
		self.assertEqual([log.document_name for log in logs], [campaign.name])
		self.assertEqual(logs[0].subject, "Free fertiliser")

	def test_a_friend_added_and_later_active(self):
		referral = frappe.get_doc(
			{"doctype": "Customer Referral", "referrer": self.customer, "referred_name": "Thandi Events"}
		).insert(ignore_permissions=True)
		self.assertEqual(get_logs("Referral Added")[0].subject, "Referral added")
		self.assertIn("Thandi Events signed up with your link", get_logs("Referral Added")[0].email_content)
		status = "portal.services.referrals.get_friend_status"
		with patch(status, return_value="Active"):
			notification_events.send_referrals_active()
			notification_events.send_referrals_active()
		logs = get_logs("Referral Active")
		self.assertEqual([log.document_name for log in logs], [referral.name])
		self.assertEqual(logs[0].subject, "Referral active")
		self.assertIn("Thandi Events has started paying", logs[0].email_content)

	def test_the_push_obeys_the_setting_of_its_kind(self):
		self.subscribe(reminders=False, invoices=True)
		visit = make_visit(self.customer, self.address, scheduled_date=add_days(getdate(), 1))
		with patch(SEND) as send:
			notification_events.send_visit_reminder(visit)
		send.assert_not_called()
		self.assertEqual(len(get_logs("Visit Tomorrow")), 1, "the list still gets it")
		with patch(SEND) as send:
			notification_events.send_payment_received(
				frappe._dict(
					name="PE-EVENTS-3",
					payment_type="Receive",
					party_type="Customer",
					party=self.customer,
					paid_amount=10,
					references=[frappe._dict(reference_doctype="Sales Invoice")],
				)
			)
		send.assert_called_once()
