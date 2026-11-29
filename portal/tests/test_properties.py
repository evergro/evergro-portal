import frappe
from frappe.tests.utils import FrappeTestCase

from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_plan, make_service_item, make_subscription


class TestPropertyFields(FrappeTestCase):
	def test_the_property_fields_exist(self):
		self.assertEqual(frappe.get_meta("Address").get_field("image").fieldtype, "Attach Image")
		self.assertEqual(frappe.get_meta("Address").get_field("custom_access_notes").fieldtype, "Small Text")
		service_address = frappe.get_meta("Subscription").get_field("custom_service_address")
		self.assertEqual((service_address.fieldtype, service_address.options), ("Link", "Address"))

	def test_the_fields_are_fixtures_of_the_app(self):
		fixtures = frappe.get_hooks("fixtures", app_name="portal")[0]["filters"][0][2]
		for name in ("Address-image", "Address-custom_access_notes", "Subscription-custom_service_address"):
			self.assertIn(name, fixtures)


class TestServiceAddress(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.mine = make_customer_with_login("service-address-mine@example.com", "Service Address Mine")
		cls.theirs = make_customer_with_login("service-address-theirs@example.com", "Service Address Theirs")
		make_service_item("Test Property Lawn")
		cls.plan = make_plan("Test Property Lawn R800", "Test Property Lawn", monthly_cost=800)

	def test_a_plan_can_point_at_its_own_customers_address(self):
		address = make_address(self.mine)
		subscription = make_subscription(self.mine, self.plan, service_address=address)
		self.assertEqual(frappe.db.get_value("Subscription", subscription, "custom_service_address"), address)

	def test_a_plan_cannot_point_at_another_customers_address(self):
		their_address = make_address(self.theirs)
		with self.assertRaisesRegex(frappe.ValidationError, "is not an address of"):
			make_subscription(self.mine, self.plan, service_address=their_address)

	def test_a_plan_without_a_service_address_still_saves(self):
		self.assertTrue(make_subscription(self.mine, self.plan))
