import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services.customer import assert_owns, get_customer_for_session
from portal.tests.utils import make_customer_with_login, make_user_without_customer


class TestCustomerLookup(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_a_customer_user_gets_their_own_customer(self):
		customer = make_customer_with_login("lookup-one@example.com")
		frappe.set_user("lookup-one@example.com")
		self.assertEqual(get_customer_for_session(), customer)

	def test_each_user_gets_their_own_customer(self):
		first = make_customer_with_login("lookup-a@example.com")
		second = make_customer_with_login("lookup-b@example.com")
		frappe.set_user("lookup-b@example.com")
		self.assertEqual(get_customer_for_session(), second)
		self.assertNotEqual(first, second)

	def test_a_user_with_no_customer_gets_the_clear_error(self):
		make_user_without_customer("lookup-none@example.com")
		frappe.set_user("lookup-none@example.com")
		with self.assertRaises(frappe.PermissionError):
			get_customer_for_session()

	def test_a_user_linked_to_two_customers_gets_the_clear_error(self):
		make_customer_with_login("lookup-two@example.com", "Test Two A")
		other = make_customer_with_login("lookup-other@example.com", "Test Two B")
		other_doc = frappe.get_doc("Customer", other)
		other_doc.append("portal_users", {"user": "lookup-two@example.com"})
		other_doc.save(ignore_permissions=True)
		frappe.set_user("lookup-two@example.com")
		with self.assertRaises(frappe.PermissionError):
			get_customer_for_session()

	def test_a_guest_is_refused(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_customer_for_session()

	def test_assert_owns_accepts_their_own_record(self):
		customer = make_customer_with_login("owns-one@example.com")
		assert_owns("Customer", customer, customer, "name")

	def test_assert_owns_says_not_found_for_another_customers_record(self):
		mine = make_customer_with_login("owns-mine@example.com")
		theirs = make_customer_with_login("owns-theirs@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			assert_owns("Customer", theirs, mine, "name")

	def test_assert_owns_says_not_found_for_a_missing_record(self):
		mine = make_customer_with_login("owns-missing@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			assert_owns("Customer", "No Such Customer", mine, "name")
