import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services.customer import (
	NotLinkedToCustomer,
	assert_owns,
	get_customer_for_session,
	get_customers_for_session,
	switch_customer_for_session,
)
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

	def test_a_user_with_two_customers_gets_the_first_by_name(self):
		make_customer_with_login("lookup-two@example.com", "Test Two B")
		make_customer_with_login("lookup-two@example.com", "Test Two A")
		frappe.set_user("lookup-two@example.com")
		self.assertEqual(get_customer_for_session(), "Test Two A")
		self.assertEqual(get_customers_for_session(), ["Test Two A", "Test Two B"])

	def test_switching_changes_the_active_customer_and_is_remembered(self):
		make_customer_with_login("lookup-switch@example.com", "Test Switch A")
		make_customer_with_login("lookup-switch@example.com", "Test Switch B")
		frappe.set_user("lookup-switch@example.com")
		switch_customer_for_session("Test Switch B")
		self.assertEqual(get_customer_for_session(), "Test Switch B")
		switch_customer_for_session("Test Switch A")
		self.assertEqual(get_customer_for_session(), "Test Switch A")

	def test_a_stored_choice_that_is_no_longer_theirs_falls_back_to_the_first(self):
		make_customer_with_login("lookup-stale@example.com", "Test Stale A")
		make_customer_with_login("lookup-stale@example.com", "Test Stale B")
		frappe.set_user("lookup-stale@example.com")
		switch_customer_for_session("Test Stale B")
		frappe.db.set_value("Customer", "Test Stale B", "disabled", 1)
		self.assertEqual(get_customer_for_session(), "Test Stale A")

	def test_a_disabled_customer_is_skipped(self):
		make_customer_with_login("lookup-off@example.com", "Test Off A")
		make_customer_with_login("lookup-off@example.com", "Test Off B")
		frappe.db.set_value("Customer", "Test Off A", "disabled", 1)
		frappe.set_user("lookup-off@example.com")
		self.assertEqual(get_customers_for_session(), ["Test Off B"])

	def test_a_user_whose_only_customer_is_disabled_is_refused(self):
		make_customer_with_login("lookup-closed@example.com", "Test Closed")
		frappe.db.set_value("Customer", "Test Closed", "disabled", 1)
		frappe.set_user("lookup-closed@example.com")
		with self.assertRaises(frappe.PermissionError):
			get_customer_for_session()

	def test_switching_to_a_customer_that_is_not_theirs_says_not_found(self):
		make_customer_with_login("lookup-mine@example.com", "Test Mine")
		make_customer_with_login("lookup-theirs@example.com", "Test Theirs")
		frappe.set_user("lookup-mine@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			switch_customer_for_session("Test Theirs")
		self.assertEqual(get_customer_for_session(), "Test Mine")

	def test_a_guest_cannot_switch(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			switch_customer_for_session("Anything")

	def test_a_user_with_no_customer_gets_its_own_error_so_the_screen_can_tell(self):
		make_user_without_customer("lookup-own-error@example.com")
		frappe.set_user("lookup-own-error@example.com")
		with self.assertRaises(NotLinkedToCustomer):
			get_customer_for_session()

	def test_a_guest_is_refused_with_the_plain_permission_error(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError) as raised:
			get_customer_for_session()
		self.assertNotIsInstance(raised.exception, NotLinkedToCustomer)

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
