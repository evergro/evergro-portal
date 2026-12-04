import frappe
from frappe.contacts.doctype.address.address import address_query
from frappe.tests.utils import FrappeTestCase

from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address


class TestAddressSearch(FrappeTestCase):
	"""Spec 040: a Service Address link in Desk shows the street, not only the country, and keeps the party filter."""

	def test_the_suggestions_show_the_street_and_only_the_partys_addresses(self):
		customer = make_customer_with_login("address-search@example.com", "Address Search Customer")
		other = make_customer_with_login("address-search-other@example.com", "Address Search Other")
		mine = make_address(customer, "12 Search Street")
		theirs = make_address(other, "99 Other Street")
		rows = address_query(
			"Address", "", "name", 0, 20, {"link_doctype": "Customer", "link_name": customer}
		)
		names = [row[0] for row in rows]
		self.assertIn(mine, names)
		self.assertNotIn(theirs, names)
		self.assertIn("12 Search Street", " ".join(str(value) for value in rows[names.index(mine)]))

	def test_the_search_fields_are_set(self):
		self.assertEqual(frappe.get_meta("Address").search_fields, "address_line1, address_line2, city")
