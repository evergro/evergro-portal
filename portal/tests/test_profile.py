import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api.portal import get_customers, get_profile, switch_customer
from portal.tests.utils import get_type_keys, make_customer_with_login, make_user_without_customer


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

	def test_one_login_with_two_customers_sees_the_active_one_and_can_switch(self):
		make_customer_with_login("profile-two@example.com", "Personal Account")
		make_customer_with_login("profile-two@example.com", "Business Account")
		frappe.set_user("profile-two@example.com")
		self.assertEqual(get_profile()["name"], "Business Account")
		switch_customer("Personal Account")
		self.assertEqual(get_profile()["name"], "Personal Account")
		switch_customer("Business Account")
		self.assertEqual(get_profile()["name"], "Business Account")

	def test_the_customer_list_marks_the_active_one(self):
		make_customer_with_login("profile-list@example.com", "List Personal")
		make_customer_with_login("profile-list@example.com", "List Business")
		frappe.set_user("profile-list@example.com")
		switch_customer("List Personal")
		self.assertEqual(
			get_customers(),
			[
				{"id": "List Business", "name": "List Business", "isActive": False},
				{"id": "List Personal", "name": "List Personal", "isActive": True},
			],
		)

	def test_a_customer_list_item_has_the_keys_of_the_type(self):
		make_customer_with_login("profile-keys@example.com", "Keys Customer")
		frappe.set_user("profile-keys@example.com")
		self.assertEqual(sorted(get_customers()[0]), sorted(get_type_keys("CustomerAccount")))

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
