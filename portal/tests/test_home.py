import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api.portal import get_home
from portal.tests.utils import get_type_keys, make_customer_with_login


class TestHome(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_the_response_has_the_keys_of_the_home_type(self):
		make_customer_with_login("home-keys@example.com", "Home Keys Customer")
		frappe.set_user("home-keys@example.com")
		self.assertEqual(sorted(get_home()), sorted(get_type_keys("HomeData")))

	def test_the_greeting_is_the_persons_first_name_not_the_customers(self):
		make_customer_with_login("home-name@example.com", "Greenfield Estates", "Hana Home")
		frappe.set_user("home-name@example.com")
		self.assertEqual(get_home()["firstName"], "Hana")

	def test_a_new_customer_has_no_visits_yet(self):
		make_customer_with_login("home-empty@example.com", "Home Empty Customer")
		frappe.set_user("home-empty@example.com")
		home = get_home()
		self.assertIsNone(home["nextVisit"])
		self.assertIsNone(home["lastVisit"])

	def test_a_guest_is_refused(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_home()
