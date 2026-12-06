from pathlib import Path

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.tests.utils import make_customer_with_login, make_user_without_customer


class TestFixtures(FrappeTestCase):
	def test_no_fixture_names_a_host(self):
		"""A link a customer is sent must follow the site's host_name, so a fixture never writes a host."""
		for fixture in Path(frappe.get_app_path("portal", "fixtures")).glob("*.json"):
			text = fixture.read_text()
			for host in ("erp.landscapers", "localhost", ":8000", "evergro.local"):
				self.assertNotIn(host, text, f"{fixture.name} names {host}")

	def test_customer_with_login_has_a_portal_user_row(self):
		customer = make_customer_with_login("fixture-one@example.com")
		self.assertTrue(
			frappe.db.exists("Portal User", {"parent": customer, "user": "fixture-one@example.com"})
		)

	def test_user_without_customer_has_no_portal_user_row(self):
		make_user_without_customer("fixture-none@example.com")
		self.assertFalse(frappe.db.exists("Portal User", {"user": "fixture-none@example.com"}))
