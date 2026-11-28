import frappe
from frappe.tests.utils import FrappeTestCase

from portal.tests.utils import make_customer_with_login, make_user_without_customer


class TestFixtures(FrappeTestCase):
	def test_customer_with_login_has_a_portal_user_row(self):
		customer = make_customer_with_login("fixture-one@example.com")
		self.assertTrue(
			frappe.db.exists("Portal User", {"parent": customer, "user": "fixture-one@example.com"})
		)

	def test_user_without_customer_has_no_portal_user_row(self):
		make_user_without_customer("fixture-none@example.com")
		self.assertFalse(frappe.db.exists("Portal User", {"user": "fixture-none@example.com"}))
