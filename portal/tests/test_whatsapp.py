"""The WhatsApp sender (spec 061 Decision 39): dry run while the switch is off, quiet hours, security, opt-out, phone and
marketing opt-in. Only the HTTP call is patched."""

import re
from datetime import datetime, timedelta
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import customer_notifications, whatsapp
from portal.tests.utils import make_customer_with_login

EMAIL = "whatsapp-test@example.com"
PHONE = "0821234567"
HTTP = "frappe_whatsapp.frappe_whatsapp.doctype.whatsapp_message.whatsapp_message.WhatsAppMessage.notify"
NOON = datetime(2026, 12, 17, 12, 0, tzinfo=whatsapp.SOUTH_AFRICA)
NIGHT = datetime(2026, 12, 17, 21, 30, tzinfo=whatsapp.SOUTH_AFRICA)
VALUES = {"first_name": "Thandi", "old_date": "Monday", "new_date": "Wednesday"}


def at(moment):
	return patch("portal.services.whatsapp.get_current_time", return_value=moment)


class TestWhatsApp(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login(EMAIL, "Whatsapp Tester")
		frappe.db.set_value("Customer", cls.customer, "mobile_no", PHONE)
		if not frappe.db.exists("WhatsApp Account", {"is_default_outgoing": 1}):
			frappe.get_doc(
				{
					"doctype": "WhatsApp Account",
					"account_name": "Portal test account",
					"is_default_outgoing": 1,
				}
			).insert(ignore_permissions=True)
		for name in ("visit_skipped", "visit_moved", "area_opened", "security_password_changed"):
			if not frappe.db.exists("WhatsApp Templates", {"template_name": name}):
				frappe.get_doc(
					{
						"doctype": "WhatsApp Templates",
						"name": f"{name}-en",
						"template_name": name,
						"template": "x",
						"language_code": "en",
					}
				).db_insert()

	def setUp(self):
		frappe.db.set_value("Customer", self.customer, "mobile_no", PHONE)
		frappe.db.delete("Customer Notification Setting", {"customer": self.customer})
		frappe.db.delete("Comment", {"reference_doctype": "Customer", "reference_name": self.customer})
		frappe.db.delete("WhatsApp Message", {"reference_name": self.customer})
		self.set_switch(1)

	def set_switch(self, value):
		frappe.db.set_single_value("Evergro Portal Settings", "whatsapp_enabled", value)
		frappe.db.set_single_value("Evergro Portal Settings", "portal_url", "https://portal.example.co.za")
		frappe.db.set_single_value("Evergro Portal Settings", "support_phone", "082 000 0000")
		frappe.clear_document_cache("Evergro Portal Settings", "Evergro Portal Settings")

	def comments(self, subject):
		return frappe.get_all(
			"Comment",
			{"reference_name": self.customer, "subject": subject},
			["content"],
			order_by="creation asc",
		)

	def send(self, name="visit_skipped", moment=NOON, values=VALUES):
		with at(moment), patch(HTTP) as http:
			result = whatsapp.send_template(self.customer, name, values)
		return result, http

	def test_every_template_numbers_its_variables_in_step(self):
		for name, template in whatsapp.get_templates().items():
			found = sorted({int(n) for n in re.findall(r"{{(\d+)}}", template["body"])})
			self.assertEqual(found, list(range(1, len(template["variables"]) + 1)), name)
			self.assertLessEqual(len(re.findall(r"[\U0001F300-\U0001FAFF]", template["body"])), 1, name)
			self.assertNotRegex(template["body"], r"{{\d+}}[^{]{0,1}$", name)

	def test_kind_templates_use_the_notification_setting_of_the_kind(self):
		for kind, setting in customer_notifications.SETTING_KINDS.items():
			template = whatsapp.get_template_for_kind(kind)
			if template:
				self.assertEqual(template["setting"], setting, kind)

	def test_switch_off_records_a_masked_dry_run_and_sends_nothing(self):
		self.set_switch(0)
		result, http = self.send()
		self.assertEqual(result, "dry_run")
		http.assert_not_called()
		text = self.comments(whatsapp.DRY_RUN)[0].content
		self.assertIn("visit_skipped", text)
		self.assertIn("567", text[text.index("to ") :])
		self.assertNotIn(PHONE[1:], text)
		self.assertNotIn("27821234567", text)

	def test_switch_on_inside_hours_sends_one_message(self):
		result, http = self.send()
		self.assertEqual(result, "sent")
		http.assert_called_once()
		message = frappe.get_last_doc("WhatsApp Message", {"reference_name": self.customer})
		self.assertEqual(message.to, "27821234567")
		self.assertEqual(frappe.parse_json(message.body_param)["3"], "Wednesday")

	def test_outside_hours_queues_for_seven_the_next_morning_then_sends(self):
		result, http = self.send(moment=NIGHT)
		self.assertEqual(result, "queued")
		http.assert_not_called()
		queued = frappe.parse_json(self.comments(whatsapp.QUEUED)[0].content)
		self.assertEqual(queued["send_at"], "2026-12-18T07:00:00+02:00")
		with at(NIGHT + timedelta(hours=9, minutes=31)), patch(HTTP) as http:
			whatsapp.send_queued_messages()
		http.assert_called_once()
		self.assertEqual(len(self.comments(whatsapp.SENT)), 1)

	def test_a_queued_message_waits_until_the_window_opens(self):
		self.send(moment=NIGHT)
		with at(NIGHT + timedelta(hours=2)), patch(HTTP) as http:
			whatsapp.send_queued_messages()
		http.assert_not_called()
		self.assertEqual(len(self.comments(whatsapp.QUEUED)), 1)

	def test_security_messages_ignore_hours_and_switches(self):
		for channel_switch in ({"reminders": 0, "completed": 0, "invoices": 0},):
			customer_notifications_row = frappe.get_doc(
				{
					"doctype": "Customer Notification Setting",
					"customer": self.customer,
					"channel": "WhatsApp",
					**channel_switch,
				}
			).insert(ignore_permissions=True)
			self.assertTrue(customer_notifications_row.name)
		values = {"first_name": "Thandi"}
		result, http = self.send("security_password_changed", NIGHT, values)
		self.assertEqual(result, "sent")
		http.assert_called_once()
		body = frappe.get_last_doc("WhatsApp Message", {"reference_name": self.customer}).body_param
		self.assertIn("https://portal.example.co.za", body)
		self.assertIn("082 000 0000", body)

	def test_a_customer_who_opted_out_gets_nothing(self):
		frappe.get_doc(
			{
				"doctype": "Customer Notification Setting",
				"customer": self.customer,
				"channel": "WhatsApp",
				"reminders": 0,
			}
		).insert(ignore_permissions=True)
		result, http = self.send()
		self.assertEqual(result, "skipped: opted out")
		http.assert_not_called()
		self.assertFalse(self.comments(whatsapp.DRY_RUN))

	def test_no_phone_means_no_message_and_no_dry_run(self):
		frappe.db.set_value("Customer", self.customer, "mobile_no", "")
		frappe.db.set_value("User", EMAIL, "mobile_no", "")
		result, http = self.send()
		self.assertEqual(result, "skipped: no phone")
		http.assert_not_called()
		self.assertFalse(self.comments(whatsapp.DRY_RUN))

	def test_marketing_needs_the_opt_in_tick(self):
		values = {"first_name": "Thandi", "suburb": "Linden", "link": "https://x.example/r"}
		result, _http = self.send("area_opened", NOON, values)
		self.assertEqual(result, "skipped: opted out")
		frappe.get_doc(
			{
				"doctype": "Customer Notification Setting",
				"customer": self.customer,
				"channel": "WhatsApp",
				"promotions": 1,
			}
		).insert(ignore_permissions=True)
		result, _http = self.send("area_opened", NOON, values)
		self.assertEqual(result, "sent")

	def test_a_missing_variable_is_logged_without_the_phone_and_does_not_break_the_caller(self):
		with at(NOON), patch(HTTP):
			result = whatsapp.send_template(self.customer, "visit_skipped", {"first_name": "Thandi"})
		self.assertEqual(result, "failed")
		log = frappe.get_last_doc("Error Log")
		self.assertNotIn(PHONE, (log.error or "") + (log.method or ""))

	def test_notify_sends_the_whatsapp_copy_once(self):
		with patch("portal.services.push.send_logs"), at(NOON), patch(HTTP) as http:
			args = (
				self.customer,
				"Visit Moved",
				"Visit moved",
				"We moved it",
				"/portal/schedule",
				("Customer", self.customer),
			)
			customer_notifications.notify(
				*args, whatsapp_values={"old_date": "Monday", "new_date": "Wednesday"}
			)
			customer_notifications.notify(
				*args, whatsapp_values={"old_date": "Monday", "new_date": "Wednesday"}
			)
		self.assertEqual(http.call_count, 1)

	def test_window_helper_handles_before_inside_and_after(self):
		settings = frappe.get_single("Evergro Portal Settings")
		early = datetime(2026, 12, 17, 5, 0, tzinfo=whatsapp.SOUTH_AFRICA)
		self.assertEqual(whatsapp.get_next_send_time(early, settings).hour, 7)
		self.assertEqual(whatsapp.get_next_send_time(NOON, settings), NOON)
		self.assertEqual(whatsapp.get_next_send_time(NIGHT, settings).day, 18)
