import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api.portal import get_support
from portal.tests.utils import get_type_keys, make_customer_with_login


COMMAND = "portal.api.promo.get_public_support"


def get_default_company() -> str:
	return frappe.db.get_single_value("Global Defaults", "default_company")


class TestSupport(FrappeTestCase):
	def setUp(self):
		make_customer_with_login("support@example.com", "Support Customer")
		self.company = get_default_company()

	def tearDown(self):
		frappe.set_user("Administrator")

	def set_numbers(self, phone: str, whatsapp: str):
		frappe.db.set_value("Company", self.company, {"phone_no": phone, "custom_whatsapp": whatsapp})

	def test_it_returns_the_numbers_of_the_default_company(self):
		self.set_numbers("011 555 0100", "27115550100")
		frappe.set_user("support@example.com")
		self.assertEqual(get_support(), {"phone": "011 555 0100", "whatsapp": "27115550100"})

	def test_the_response_has_the_keys_of_the_support_type(self):
		frappe.set_user("support@example.com")
		self.assertEqual(sorted(get_support()), sorted(get_type_keys("Support")))

	def test_an_empty_whatsapp_number_gives_an_empty_string(self):
		self.set_numbers("011 555 0100", "")
		frappe.set_user("support@example.com")
		self.assertEqual(get_support()["whatsapp"], "")

	def test_a_guest_is_refused(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_support()


class TestPublicSupport(FrappeTestCase):
	def setUp(self):
		from werkzeug.test import EnvironBuilder
		from werkzeug.wrappers import Request

		frappe.local.request = Request(EnvironBuilder().get_environ())
		frappe.local.request_ip = "203.0.113.7"
		self.cache_key = frappe.cache.make_key(f"rl:{COMMAND}:{frappe.local.request_ip}")
		frappe.cache.delete_value(self.cache_key, make_keys=False)

	def become_guest(self):
		# set_user resets the form, and the limiter counts calls by command and IP
		frappe.set_user("Guest")
		frappe.form_dict["cmd"] = COMMAND

	def tearDown(self):
		frappe.cache.delete_value(self.cache_key, make_keys=False)
		frappe.local.request = None
		frappe.set_user("Administrator")

	def test_it_is_open_to_guests(self):
		from portal.api.promo import get_public_support

		self.assertIn(get_public_support, frappe.guest_methods)

	def test_a_guest_gets_the_two_numbers_and_nothing_else(self):
		from portal.api.promo import get_public_support

		frappe.db.set_value(
			"Company", get_default_company(), {"phone_no": "011 555 0100", "custom_whatsapp": "27115550100"}
		)
		self.become_guest()
		self.assertEqual(get_public_support(), {"phone": "011 555 0100", "whatsapp": "27115550100"})

	def test_too_many_calls_in_a_minute_are_refused(self):
		from portal.api.promo import get_public_support

		self.become_guest()
		for _call in range(30):
			get_public_support()
		with self.assertRaises(frappe.RateLimitExceededError):
			get_public_support()
