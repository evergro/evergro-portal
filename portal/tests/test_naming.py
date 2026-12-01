import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services.naming import get_code, get_free_code


class TestCode(FrappeTestCase):
	def test_a_person_gets_the_first_letters_of_name_and_surname(self):
		self.assertEqual(get_code("Fikile Nkosi", False, "5235 Main Road", "Silverton"), "FN5235SI")

	def test_a_middle_name_is_skipped(self):
		self.assertEqual(get_code("Fikile Thandi Nkosi", False, "1 Main Road", "Soweto"), "FN0001SO")

	def test_a_company_gets_the_first_two_letters_of_its_name(self):
		self.assertEqual(get_code("Green Acres Estate", True, "12 Oak Street", "Pretoria"), "GR0012PR")

	def test_a_one_word_name_gets_its_first_two_letters(self):
		self.assertEqual(get_code("Madonsela", False, "7 Elm Street", "Midrand"), "MA0007MI")

	def test_the_first_number_counts_and_a_long_one_keeps_its_last_four_digits(self):
		self.assertEqual(get_code("Ann Lee", False, "Unit 4, 12 Oak Street", "Centurion"), "AL0004CE")
		self.assertEqual(get_code("Ann Lee", False, "123456 Long Road", "Centurion"), "AL3456CE")

	def test_no_street_number_gives_zeros(self):
		self.assertEqual(get_code("Ann Lee", False, "Plot on the hill", "Centurion"), "AL0000CE")

	def test_accents_become_plain_letters(self):
		self.assertEqual(get_code("Émile Ölund", False, "3 Rue", "Éden"), "EO0003ED")

	def test_no_code_without_a_name_or_a_city(self):
		self.assertIsNone(get_code("", False, "3 Main Road", "Soweto"))
		self.assertIsNone(get_code("Ann Lee", False, "3 Main Road", ""))

	def test_a_clash_changes_the_digits(self):
		taken = {"FN5235SI", "FN5236SI"}
		self.assertEqual(get_free_code("FN5235SI", lambda name: name in taken), "FN5237SI")

	def test_the_digits_wrap_after_9999(self):
		self.assertEqual(get_free_code("FN9999SI", lambda name: name == "FN9999SI"), "FN0000SI")


def make_customer(name: str, customer_type: str = "Individual", **address):
	customer = frappe.get_doc(
		{
			"doctype": "Customer",
			"customer_name": name,
			"customer_type": customer_type,
			"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
			"territory": frappe.db.get_value("Territory", {"is_group": 0}),
		}
	)
	customer.update(address)
	return customer.insert(ignore_permissions=True)


class TestRecordNames(FrappeTestCase):
	def test_a_new_customer_with_an_address_is_named_by_the_code(self):
		customer = make_customer(
			"Zola Xaba", address_line1="9871 Test Road", city="Qwaqwa", country="South Africa"
		)
		self.assertEqual(customer.name, "ZX9871QW")

	def test_a_second_customer_with_the_same_code_gets_the_next_digits(self):
		first = make_customer(
			"Zola Xaba", address_line1="9881 Test Road", city="Qwaqwa", country="South Africa"
		)
		second = make_customer(
			"Zinzi Xulu", address_line1="9881 Test Road", city="Qwaqwa", country="South Africa"
		)
		self.assertEqual((first.name, second.name), ("ZX9881QW", "ZX9882QW"))

	def test_a_customer_without_an_address_keeps_the_standard_name(self):
		customer = make_customer("Zola Xaba")
		self.assertFalse(customer.name.startswith("ZX"))

	def test_the_primary_address_is_named_line_one_and_the_customer(self):
		customer = make_customer(
			"Zola Xaba", address_line1="9891 Test Road", city="Qwaqwa", country="South Africa"
		)
		self.assertEqual(customer.customer_primary_address, "9891 Test Road - ZX9891QW")

	def test_a_clashing_address_gets_a_suffix(self):
		customer = make_customer(
			"Zola Xaba", address_line1="9901 Test Road", city="Qwaqwa", country="South Africa"
		)
		address = frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": "Second",
				"address_type": "Shipping",
				"address_line1": "9901 Test Road",
				"city": "Qwaqwa",
				"country": "South Africa",
				"links": [{"link_doctype": "Customer", "link_name": customer.name}],
			}
		).insert(ignore_permissions=True)
		self.assertEqual(address.name, "9901 Test Road - ZX9901QW-1")

	def test_an_address_without_a_customer_keeps_the_standard_name(self):
		address = frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": "Loose",
				"address_type": "Billing",
				"address_line1": "1 Loose Road",
				"city": "Qwaqwa",
				"country": "South Africa",
			}
		).insert(ignore_permissions=True)
		self.assertTrue(address.name.startswith("Loose-"))

	def test_an_erpnext_lead_gets_ld_and_the_code(self):
		lead = frappe.get_doc(
			{"doctype": "Lead", "first_name": "Zola", "last_name": "Xaba", "city": "Qwaqwa"}
		)
		lead.address_line1 = "9911 Test Road"
		lead.insert(ignore_permissions=True)
		self.assertEqual(lead.name, "LD-ZX9911QW")

	def test_a_crm_lead_gets_crm_ld_and_the_code(self):
		if not frappe.db.exists("DocType", "CRM Lead"):
			self.skipTest("CRM is not installed")
		lead = frappe.get_doc({"doctype": "CRM Lead", "first_name": "Zola", "last_name": "Xaba"})
		lead.address_line1 = "9921 Test Road"
		lead.city = "Qwaqwa"
		lead.insert(ignore_permissions=True)
		self.assertEqual(lead.name, "CRM-LD-ZX9921QW")

	def test_a_crm_lead_without_an_address_keeps_the_crm_name(self):
		if not frappe.db.exists("DocType", "CRM Lead"):
			self.skipTest("CRM is not installed")
		lead = frappe.get_doc({"doctype": "CRM Lead", "first_name": "Zola", "last_name": "Xaba"})
		lead.insert(ignore_permissions=True)
		self.assertTrue(lead.name.startswith("CRM-LEAD-"))
