"""The events of spec 049 Phase B: each writes one row per login and record, worded with its key facts and opening its
screen, and pushes only where the customer's Push setting for its kind allows. The push service is mocked."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, getdate

from portal.services import billing_events, notification_events, notifications
from portal.services.serializers import get_visit_date_text
from portal.tests.payment_utils import make_card
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_plan, make_service_item, make_subscription, make_visit

EMAIL = "events-more@example.com"
SEND = "portal.services.push.webpush"
INVOICE = frappe._dict(name="SINV-MORE-1", customer=None, grand_total=650, due_date="2026-12-03")
# frappe_paystack's reminders: day 3, and day 14 with the late fee
DAY_3, DAY_14 = "2026-12-06", "2026-12-17"


def get_logs(kind: str) -> list:
	return frappe.get_all(
		"Notification Log",
		filters={"for_user": EMAIL, "type": kind},
		fields=["subject", "email_content", "link", "document_type", "document_name"],
		order_by="creation asc",
	)


class TestNotificationEventsMore(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login(EMAIL, "Events More Customer")
		cls.address = make_address(cls.customer, "12 Oak Street")
		cls.plan = make_plan("Events More Plan", make_service_item("Events More Cut", target_rate=150), 650)
		INVOICE.customer = cls.customer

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
				"endpoint": "https://push.example.com/send/more",
				"p256dh": "key",
				"auth": "secret",
			}
		).insert(ignore_permissions=True)
		notifications.save_settings(self.customer, "push", settings)

	def test_quote_sent_once_with_its_link_and_key(self):
		quotation = frappe._dict(name="QTN-MORE-1", quotation_to="Customer", party_name=self.customer)
		with patch("portal.services.quote_link.get_share_key", return_value="abc123"):
			billing_events.send_quote_sent(quotation)
			billing_events.send_quote_sent(quotation)
		logs = get_logs("Quote Sent")
		self.assertEqual(len(logs), 1)
		self.assertIn("QTN-MORE-1 is ready", logs[0].email_content)
		self.assertEqual(logs[0].link, "/portal/quotes/QTN-MORE-1")

	def test_a_quote_for_a_lead_writes_nothing(self):
		billing_events.send_quote_sent(frappe._dict(name="QTN-2", quotation_to="Lead", party_name="LEAD-1"))
		self.assertEqual(get_logs("Quote Sent"), [])

	def test_card_saved_names_the_card_once_when_it_is_inserted(self):
		card = frappe.get_doc("Paystack Customer Authorization", make_card(self.customer, last4="4081"))
		billing_events.send_card_saved(card)
		logs = get_logs("Card Saved")
		self.assertEqual(len(logs), 1)
		self.assertIn("Visa ending 4081", logs[0].email_content)
		self.assertEqual(logs[0].link, "/portal/account/payments/card")

	def test_payment_failed_only_for_a_saved_card_charge_and_opens_the_checkout(self):
		log = frappe._dict(
			name="PSLOG-MORE-1",
			status="Failed",
			linked_doctype="Sales Invoice",
			linked_docname=INVOICE.name,
			customer_authorization="CARD-1",
			amount=650,
		)
		with patch.object(billing_events, "get_invoice", return_value=INVOICE):
			billing_events.send_payment_failed(frappe._dict(log, status="Pending"))
			billing_events.send_payment_failed(frappe._dict(log, customer_authorization=None))
			self.assertEqual(get_logs("Payment Failed"), [])
			billing_events.send_payment_failed(log)
			billing_events.send_payment_failed(log)
		logs = get_logs("Payment Failed")
		self.assertEqual(len(logs), 1)
		self.assertIn("declined for invoice SINV-MORE-1 (R650,00)", logs[0].email_content)
		self.assertEqual(logs[0].link, "/portal/account/payments/checkout?invoice=SINV-MORE-1")

	def test_overdue_reminders_and_the_late_fee(self):
		rows = [frappe._dict(sales_invoice=INVOICE.name)]
		first = frappe._dict(
			name="DUN-1",
			customer=self.customer,
			overdue_payments=rows,
			dunning_fee=0,
			total_outstanding=650,
			posting_date=DAY_3,
		)
		third = frappe._dict(first, name="DUN-3", dunning_fee=65, posting_date=DAY_14)
		with patch.object(billing_events, "get_invoice", return_value=INVOICE):
			billing_events.send_invoice_overdue(first)
			billing_events.send_invoice_overdue(first)
			billing_events.send_invoice_overdue(third)
		logs = get_logs("Invoice Overdue")
		self.assertEqual([log.subject for log in logs], ["Invoice 3 days overdue", "Late fee added"])
		self.assertIn("Invoice SINV-MORE-1 (R650,00) is 3 days overdue", logs[0].email_content)
		self.assertIn("14 days overdue, so we added a late fee of R65,00", logs[1].email_content)
		self.assertTrue(all(log.link.endswith("invoice=SINV-MORE-1") for log in logs))

	def test_service_paused_on_the_tag_only(self):
		tag = frappe._dict(
			name="TL-1", tag="Service Paused", document_type="Customer", document_name=self.customer
		)
		billing_events.send_service_paused(frappe._dict(tag, tag="VIP"))
		billing_events.send_service_paused(tag)
		billing_events.send_service_paused(tag)
		# The hold switch is off by default, so nothing claims a hold (spec 069)
		self.assertEqual([log.subject for log in get_logs("Service Paused")], ["Payment overdue"])

	def test_card_expiring_a_month_before_once(self):
		month = add_months(getdate(), 1)
		card = make_card(self.customer, last4="5511")
		frappe.db.set_value(
			"Paystack Customer Authorization",
			card,
			{"exp_month": str(month.month), "exp_year": str(month.year)},
		)
		billing_events.send_cards_expiring()
		billing_events.send_cards_expiring()
		logs = [log for log in get_logs("Card Expiring") if log.document_name == card]
		self.assertEqual(len(logs), 1)
		self.assertIn(f"ending 5511 expires at the end of {month.strftime('%B')}", logs[0].email_content)

	def test_referral_reward_on_a_referrer_invoice_with_the_discount(self):
		subscription = make_subscription(self.customer, self.plan, service_address=self.address)
		frappe.db.set_value("Subscription", subscription, "additional_discount_amount", 65)
		invoice = frappe._dict(
			name="SINV-MORE-2",
			customer=self.customer,
			is_return=0,
			subscription=subscription,
			discount_amount=65,
		)
		with patch("portal.services.referrals.get_discount_percent", return_value=10):
			billing_events.send_referral_reward(invoice)
			billing_events.send_referral_reward(invoice)
		with patch("portal.services.referrals.get_discount_percent", return_value=0):
			billing_events.send_referral_reward(frappe._dict(invoice, name="SINV-MORE-3"))
		logs = get_logs("Referral Reward")
		self.assertEqual(len(logs), 1)
		self.assertIn("took R65,00 off SINV-MORE-2", logs[0].email_content)

	def test_plan_started_and_changed(self):
		name = make_subscription(self.customer, self.plan, service_address=self.address)
		self.assertEqual(len([log for log in get_logs("Plan Started") if log.document_name == name]), 1)
		subscription = frappe.get_doc("Subscription", name)
		subscription.save(ignore_permissions=True)
		self.assertEqual(get_logs("Plan Changed"), [])
		subscription.plans[0].qty = 2
		subscription.save(ignore_permissions=True)
		logs = get_logs("Plan Changed")
		self.assertEqual(len(logs), 1)
		self.assertIn("12 Oak Street, Johannesburg is now R1\xa0300,00 a month", logs[0].email_content)
		self.assertEqual(logs[0].link, f"/portal/account/properties/{self.address}")

	def test_visits_scheduled_first_then_once_when_a_month_opens(self):
		subscription = frappe.get_doc(
			"Subscription", make_subscription(self.customer, self.plan, service_address=self.address)
		)
		start = add_months(getdate(), 1).replace(day=3)
		first = make_visit(self.customer, self.address, scheduled_date=start, subscription=subscription.name)
		notification_events.send_visits_scheduled(subscription, [first.name], is_first=True)
		second = make_visit(
			self.customer, self.address, scheduled_date=add_days(start, 7), subscription=subscription.name
		)
		notification_events.send_visits_scheduled(subscription, [second.name], is_first=False)
		next_month = add_months(start, 1)
		third = make_visit(
			self.customer, self.address, scheduled_date=next_month, subscription=subscription.name
		)
		notification_events.send_visits_scheduled(subscription, [third.name], is_first=False)
		logs = get_logs("Visit Scheduled")
		self.assertEqual([log.document_name for log in logs], [first.name, third.name])
		self.assertIn("Your visits are booked. Your first is", logs[0].email_content)
		self.assertIn(f"Your {next_month.strftime('%B')} visits are booked", logs[1].email_content)

	def test_visit_skipped_and_move_requested_confirmations(self):
		visit = make_visit(self.customer, self.address, scheduled_date=add_days(getdate(), 10))
		notification_events.send_visit_skipped(visit)
		notification_events.send_visit_skipped(visit)
		visit.requested_date = add_days(getdate(), 12)
		notification_events.send_visit_change_requested(visit)
		notification_events.send_visit_change_requested(visit)
		self.assertEqual(len(get_logs("Visit Skipped")), 1)
		requests = get_logs("Visit Change Requested")
		self.assertEqual(len(requests), 2)
		self.assertIn(get_visit_date_text(add_days(getdate(), 12)), requests[0].email_content)

	def test_visit_day_changed(self):
		address = frappe.get_doc("Address", self.address)
		notification_events.send_visit_day_changed(
			self.customer, address, "Wednesday", add_days(getdate(), 14)
		)
		logs = get_logs("Visit Day Changed")
		self.assertIn("your visits at 12 Oak Street, Johannesburg are on Wednesdays", logs[0].email_content)

	def test_billing_day_changed(self):
		notification_events.send_billing_day_changed(self.customer, 25, 31)
		notification_events.send_billing_day_changed(self.customer, 31, 31)
		bodies = [log.email_content for log in get_logs("Billing Day Changed")]
		self.assertEqual(
			bodies,
			[
				"You will now be billed on the 25th of each month.",
				"You will now be billed on the last day of each month.",
			],
		)

	def test_push_follows_the_kind_setting(self):
		self.subscribe(reminders=False, invoices=True)
		with patch(SEND) as send:
			notification_events.send_visit_day_changed(
				self.customer, frappe.get_doc("Address", self.address), "Friday", add_days(getdate(), 7)
			)
			self.assertFalse(send.called)
			billing_events.send_service_paused(
				frappe._dict(
					name="TL-2", tag="Service Paused", document_type="Customer", document_name=self.customer
				)
			)
			self.assertEqual(send.call_count, 1)
		self.assertEqual(len(get_logs("Visit Day Changed")), 1)
