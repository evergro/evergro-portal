import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import portal as portal_api
from portal.services import notifications
from portal.tests.utils import make_customer_with_login

DOCTYPE = notifications.DOCTYPE


class TestNotificationSettings(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.mine = make_customer_with_login("notify-mine@example.com", "Notify Mine")
		cls.theirs = make_customer_with_login("notify-theirs@example.com", "Notify Theirs")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.delete(DOCTYPE)

	def test_the_defaults_match_the_doctype(self):
		meta = frappe.get_meta(DOCTYPE)
		for kind, value in notifications.DEFAULTS.items():
			self.assertEqual(bool(int(meta.get_field(kind).default)), value, kind)

	def test_a_read_without_a_row_gives_the_defaults_and_writes_nothing(self):
		self.assertEqual(notifications.get_settings(self.mine, "email"), notifications.DEFAULTS)
		self.assertFalse(frappe.db.exists(DOCTYPE, f"{self.mine}-Email"))
		self.assertFalse(any(notifications.get_settings(self.mine, "push").values()))

	def test_saving_the_defaults_makes_one_row_for_email_and_whatsapp(self):
		notifications.save_defaults(self.mine)
		notifications.save_defaults(self.mine)
		self.assertEqual(frappe.db.count(DOCTYPE, {"customer": self.mine}), 2)
		self.assertEqual(notifications.get_settings(self.mine, "whatsapp"), notifications.DEFAULTS)

	def test_a_second_row_for_the_same_pair_is_refused(self):
		notifications.save_defaults(self.mine)
		with self.assertRaises(frappe.DuplicateEntryError):
			frappe.get_doc({"doctype": DOCTYPE, "customer": self.mine, "channel": "Email"}).insert()

	def test_an_unknown_channel_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			notifications.get_settings(self.mine, "sms")

	def test_the_api_returns_only_the_session_customers_row(self):
		notifications.save_settings(self.theirs, "email", {"promotions": True})
		frappe.set_user("notify-mine@example.com")
		self.assertEqual(portal_api.get_notification_settings("email"), notifications.DEFAULTS)
		self.assertTrue(notifications.get_settings(self.theirs, "email")["promotions"])

	def test_a_valid_save_is_kept(self):
		saved = notifications.save_settings(self.mine, "whatsapp", {"promotions": True, "reminders": False})
		self.assertTrue(saved["promotions"])
		self.assertFalse(notifications.get_settings(self.mine, "whatsapp")["reminders"])
		self.assertTrue(notifications.get_settings(self.mine, "email")["reminders"])

	def test_the_api_saves_for_the_session_customer(self):
		frappe.set_user("notify-mine@example.com")
		portal_api.save_notification_settings("email", {"invoices": False})
		self.assertFalse(portal_api.get_notification_settings("email")["invoices"])
		self.assertTrue(notifications.get_settings(self.theirs, "email")["invoices"])

	def test_an_unknown_key_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			notifications.save_settings(self.mine, "email", {"newsletters": True})

	def test_a_value_that_is_not_a_boolean_is_refused(self):
		for value in (1, "yes", None):
			with self.subTest(value=value), self.assertRaises(frappe.ValidationError):
				notifications.save_settings(self.mine, "email", {"reminders": value})
		self.assertTrue(notifications.get_settings(self.mine, "email")["reminders"])

	def test_a_customer_with_no_row_gets_the_defaults(self):
		# A customer saves the defaults when made (spec 041); an older one may have none
		frappe.db.delete(DOCTYPE, {"customer": self.mine})
		for kind, value in notifications.DEFAULTS.items():
			for channel in ("Email", "WhatsApp"):
				with self.subTest(kind=kind, channel=channel):
					self.assertEqual(notifications.is_message_allowed(self.mine, channel, kind), value)
		self.assertEqual(frappe.db.count(DOCTYPE, {"customer": self.mine}), 0)

	def test_the_saved_choice_decides(self):
		notifications.save_settings(self.mine, "email", {"promotions": True, "invoices": False})
		self.assertTrue(notifications.is_message_allowed(self.mine, "Email", "promotions"))
		self.assertFalse(notifications.is_message_allowed(self.mine, "Email", "invoices"))
		self.assertFalse(notifications.is_message_allowed(self.mine, "WhatsApp", "promotions"))

	def test_an_unknown_kind_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			notifications.is_message_allowed(self.mine, "Email", "newsletters")
