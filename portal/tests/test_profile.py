import json

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api.portal import get_profile
from portal.tests.utils import make_customer_with_login, make_user_without_customer

TYPE_KEYS_PATH = frappe.get_app_path("portal", "..", "frontend", "src", "types", "keys.json")


class TestProfile(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_each_customer_sees_their_own_name(self):
		make_customer_with_login("profile-a@example.com", "Alice Profile")
		make_customer_with_login("profile-b@example.com", "Bob Profile")
		frappe.set_user("profile-a@example.com")
		self.assertEqual(get_profile()["name"], "Alice Profile")
		frappe.set_user("profile-b@example.com")
		self.assertEqual(get_profile()["name"], "Bob Profile")

	def test_the_response_has_the_keys_of_the_customer_type(self):
		make_customer_with_login("profile-shape@example.com", "Shape Customer")
		frappe.set_user("profile-shape@example.com")
		with open(TYPE_KEYS_PATH) as keys_file:
			expected = json.load(keys_file)["Customer"]
		self.assertEqual(sorted(get_profile()), sorted(expected))

	def test_the_avatar_is_the_initials(self):
		make_customer_with_login("profile-initials@example.com", "Thandi Nkosi")
		frappe.set_user("profile-initials@example.com")
		self.assertEqual(get_profile()["avatar"], "TN")

	def test_a_user_without_a_customer_is_refused(self):
		make_user_without_customer("profile-none@example.com")
		frappe.set_user("profile-none@example.com")
		with self.assertRaises(frappe.PermissionError):
			get_profile()

	def test_a_guest_is_refused(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_profile()
