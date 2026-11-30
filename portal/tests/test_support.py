import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api.portal import get_support
from portal.tests.utils import get_type_keys, make_customer_with_login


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
