"""WhatsApp as standard frappe_whatsapp records on the Notification Log (spec 061, 2026-12-18)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, now_datetime

from portal.patches import give_whatsapp_templates_buttons, rewrite_whatsapp_templates_in_one_voice
from portal.services import (
	customer_notifications,
	login_security,
	message_whatsapp,
	notification_events,
	notifications,
	review_ask,
)
from portal.services.whatsapp import consent, records, wording
from portal.tests.test_quote_follow_up import make_quotation
from portal.tests.utils import make_customer_with_login, make_user

EMAIL = "whatsapp-records@example.com"


class TestWhatsAppRecords(FrappeTestCase):
	def test_every_message_has_a_template_and_a_notification_that_ships_off(self):
		# A site with the old records moves to the new voice and buttons first, as the migrate patches do
		rewrite_whatsapp_templates_in_one_voice.execute()
		give_whatsapp_templates_buttons.execute()
		records.make_records()
		records.make_records()
		for message in wording.MESSAGES:
			if not records.has_addresses(message):
				continue
			name = records.get_notification_name(message)
			notification = frappe.get_doc("WhatsApp Notification", name)
			self.assertEqual(notification.disabled, 1, name)
			self.assertEqual(notification.template, f"{message.name}-en")
			self.assertEqual(notification.reference_doctype, "Notification Log")
			template = frappe.get_doc("WhatsApp Templates", f"{message.name}-en")
			self.assertEqual(template.category, message.category)
			self.assertEqual(template.footer, message.footer)

	def test_a_second_run_keeps_what_the_owner_switched_on(self):
		records.make_records()
		frappe.db.set_value("WhatsApp Notification", "Visit Moved", "disabled", 0)
		records.make_records()
		self.assertEqual(frappe.db.get_value("WhatsApp Notification", "Visit Moved", "disabled"), 0)
		frappe.db.set_value("WhatsApp Notification", "Visit Moved", "disabled", 1)


class TestWhatsAppFields(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.customer = make_customer_with_login(EMAIL, "Whatsapp Records")
		frappe.db.set_value("Customer", self.customer, "mobile_no", "0821234567")
		notifications.save_defaults(self.customer)

	def send(self, kind="Visit Moved", document=None):
		return customer_notifications.notify(
			self.customer,
			kind,
			"Visit moved",
			"Your visit is now on <b>Monday</b>.",
			"/portal/schedule/x",
			("Service Visit", document or frappe.generate_hash(length=8)),
		)

	def get_log(self, names):
		return frappe.get_doc("Notification Log", names[0])

	def test_the_log_carries_the_phone_and_the_three_values(self):
		log = self.get_log(self.send())
		self.assertEqual(log.custom_whatsapp_to, "27821234567")
		self.assertEqual(log.custom_whatsapp_text, "Your visit is now on Monday.")
		self.assertTrue(log.custom_whatsapp_link.startswith("http"))
		self.assertTrue(log.custom_whatsapp_first_name)

	def test_an_opt_out_or_a_missing_phone_leaves_the_phone_empty(self):
		notifications.save_settings(self.customer, "whatsapp", {"reminders": False})
		self.assertFalse(self.get_log(self.send()).custom_whatsapp_to)
		notifications.save_settings(self.customer, "whatsapp", {"reminders": True})
		frappe.db.set_value("Customer", self.customer, "mobile_no", "")
		self.assertFalse(self.get_log(self.send()).custom_whatsapp_to)

	def test_security_ignores_the_switches(self):
		notifications.save_settings(self.customer, "whatsapp", {"reminders": False, "invoices": False})
		user = customer_notifications.get_customer_users(self.customer)[0]
		message_whatsapp.send_to_user("New Login", user, "A new device.", "/portal", ("User", user))
		log = frappe.get_last_doc("Notification Log", {"for_user": user, "type": "New Login"})
		self.assertEqual(log.custom_whatsapp_to, "27821234567")

	def test_a_kind_with_no_whatsapp_notification_is_not_given_a_phone(self):
		self.assertFalse(self.get_log(self.send("Visit Scheduled")).custom_whatsapp_to)

	def test_one_message_for_two_logins_and_a_later_event_of_the_same_kind_is_told_again(self):
		second = make_user(f"second-{EMAIL}", "Second Login")
		customer = frappe.get_doc("Customer", self.customer)
		if second not in [row.user for row in customer.portal_users]:
			customer.append("portal_users", {"user": second})
			customer.save(ignore_permissions=True)
		document = frappe.generate_hash(length=8)

		def pause(body: str) -> list:
			names = customer_notifications.notify(
				self.customer,
				"Plan Paused",
				"Paused",
				body,
				"/portal",
				("Subscription", document),
				is_once=False,
			)
			return [self.get_log([name]).custom_whatsapp_to for name in names]

		self.assertEqual(sorted(map(bool, pause("Paused from 1 May."))), [False, True])
		self.assertEqual(sorted(map(bool, pause("Paused from 1 September."))), [False, True])
		# The same words again, long after the first time
		yesterday = add_days(now_datetime(), -1)
		frappe.db.set_value("Notification Log", {"document_name": document}, "creation", yesterday)
		self.assertEqual(sorted(map(bool, pause("Paused from 1 May."))), [False, True])

	def test_the_security_button_opens_the_password_reset(self):
		user = customer_notifications.get_customer_users(self.customer)[0]
		login_security.send_security_whatsapp(user, "Password Changed", "This was today.")
		log = frappe.get_last_doc("Notification Log", {"for_user": user, "type": "Password Changed"})
		self.assertTrue(log.custom_whatsapp_link.endswith("/login?forgot=1"))
		self.assertEqual(log.custom_whatsapp_button_path, "login?forgot=1")
		self.assertEqual(log.custom_whatsapp_text, "This was today.")

	def test_the_quote_button_opens_the_guest_page_with_its_key(self):
		quotation = make_quotation(self.customer, 0)
		log = frappe.get_last_doc("Notification Log", {"document_name": quotation.name, "type": "Quote Sent"})
		self.assertTrue(log.custom_whatsapp_button_path.startswith(f"quote/{quotation.name}?key="))
		self.assertIn("download_pdf", log.custom_whatsapp_attachment)
		self.assertTrue(log.custom_whatsapp_attachment.startswith("http"))
		self.assertEqual(log.link, f"/portal/quotes/{quotation.name}")

	def test_marketing_needs_stop_handling_and_a_number_that_has_not_opted_out(self):
		lead = frappe.get_doc(
			{"doctype": "Lead", "first_name": "Wa", "lead_name": "Wa Lead", "mobile_no": "0825550999"}
		).insert(ignore_permissions=True)
		filters = {"document_name": lead.name}
		for has_hub, has_opted_out, expected in ((False, False, 0), (True, True, 0), (True, False, 1)):
			with (
				patch.object(consent, "has_stop_handling", return_value=has_hub),
				patch.object(consent, "has_opted_out", return_value=has_opted_out),
			):
				message_whatsapp.send_to_lead("Area Opened", lead.name, "Wa", "We are here.", "/offer/x")
			self.assertEqual(frappe.db.count("Notification Log", filters), expected, (has_hub, has_opted_out))

	def test_an_invoice_the_saved_card_pays_does_not_ask_for_payment(self):
		due = add_days(now_datetime(), 3).date()
		charged = notification_events.get_invoice_issued_text("INV-1", 100, due, True)
		self.assertIn("We charge your saved card on", charged)
		self.assertNotIn("Please pay by", charged)
		self.assertIn("Please pay by", notification_events.get_invoice_issued_text("INV-1", 100, due))
		invoice = frappe._dict(
			name="INV-1",
			grand_total=100,
			due_date=due,
			customer=self.customer,
			is_return=0,
			amended_from=None,
		)
		with patch.object(notification_events, "is_charged_to_card", return_value=True):
			notification_events.send_invoice_issued(invoice)
		log = frappe.get_last_doc("Notification Log", {"document_name": "INV-1", "type": "Invoice Issued"})
		self.assertIn("We charge your saved card", log.custom_whatsapp_text)

	def test_the_review_question_is_its_own_message_only_when_switched_on(self):
		frappe.db.set_value(
			"Company",
			frappe.db.get_single_value("Global Defaults", "default_company"),
			"custom_google_review_url",
			"https://g.page/r/evergro-test/review",
		)
		records.make_records()
		with patch.object(review_ask, "get_review_link", return_value="https://g.page/x") as ask:
			log = self.get_log(self.send("Visit Done"))
			self.assertEqual((log.custom_whatsapp_template, ask.call_count), (None, 0))
		frappe.db.set_value("WhatsApp Notification", "Visit Done Review", "disabled", 0)
		self.addCleanup(frappe.db.set_value, "WhatsApp Notification", "Visit Done Review", "disabled", 1)
		with (
			patch.object(consent, "has_stop_handling", return_value=True),
			patch.object(consent, "has_opted_out", return_value=False),
			patch.object(review_ask, "get_review_link", return_value="https://g.page/x"),
		):
			log = self.get_log(self.send("Visit Done"))
		self.assertEqual(log.custom_whatsapp_template, "visit_done_review")
