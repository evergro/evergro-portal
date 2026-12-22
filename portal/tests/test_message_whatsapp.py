"""WhatsApp as standard frappe_whatsapp records on the Notification Log (spec 061, 2026-12-18)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.patches import rewrite_whatsapp_templates_in_one_voice
from portal.services import customer_notifications, message_whatsapp, notifications
from portal.tests.utils import make_customer_with_login

EMAIL = "whatsapp-records@example.com"


class TestWhatsAppRecords(FrappeTestCase):
	def test_every_message_has_a_template_and_a_notification_that_ships_off(self):
		# A site with the old records moves to the new voice first, as the migrate patch does
		rewrite_whatsapp_templates_in_one_voice.execute()
		message_whatsapp.make_records()
		message_whatsapp.make_records()
		for kind, name, category, *_ in message_whatsapp.MESSAGES:
			notification = frappe.get_doc("WhatsApp Notification", kind)
			self.assertEqual(notification.disabled, 1, kind)
			self.assertEqual(notification.template, f"{name}-en")
			self.assertEqual(notification.reference_doctype, "Notification Log")
			self.assertEqual([row.field_name for row in notification.fields], list(message_whatsapp.FIELDS))
			template = frappe.get_doc("WhatsApp Templates", f"{name}-en")
			self.assertEqual(template.category, category)
			self.assertFalse(template.template.rstrip().endswith("}}"), name)

	def test_a_second_run_keeps_what_the_owner_switched_on(self):
		message_whatsapp.make_records()
		frappe.db.set_value("WhatsApp Notification", "Visit Moved", "disabled", 0)
		message_whatsapp.make_records()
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
