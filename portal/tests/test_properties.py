import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api.portal import get_properties
from portal.services.properties import get_property_text
from portal.tests.utils import get_type_keys, make_customer_with_login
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


class TestPropertyList(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_each_property_has_the_keys_of_the_property_type(self):
		customer = make_customer_with_login("properties-keys@example.com", "Properties Keys")
		make_address(customer)
		frappe.set_user("properties-keys@example.com")
		(property_,) = get_properties()
		self.assertEqual(sorted(property_), sorted(get_type_keys("Property")))

	def test_it_lists_every_address_of_the_customer_oldest_first(self):
		customer = make_customer_with_login("properties-two@example.com", "Properties Two")
		first = make_address(customer, "24 Jacaranda Lane")
		second = make_address(customer, "8 Oxford Road")
		frappe.db.set_value("Address", second, "address_line2", "Rosebank")
		frappe.set_user("properties-two@example.com")
		listed = get_properties()
		self.assertEqual([p["id"] for p in listed], [first, second])
		self.assertEqual(
			[p["address"] for p in listed], ["24 Jacaranda Lane, Johannesburg", "8 Oxford Road, Rosebank"]
		)

	def test_a_customer_without_an_address_has_no_properties(self):
		make_customer_with_login("properties-none@example.com", "Properties None")
		frappe.set_user("properties-none@example.com")
		self.assertEqual(get_properties(), [])

	def test_another_customers_address_is_not_listed(self):
		mine = make_customer_with_login("properties-mine@example.com", "Properties Mine")
		theirs = make_customer_with_login("properties-theirs@example.com", "Properties Theirs")
		my_address = make_address(mine)
		make_address(theirs, "1 Other Street")
		frappe.set_user("properties-mine@example.com")
		self.assertEqual([p["id"] for p in get_properties()], [my_address])

	def test_a_disabled_address_is_not_listed(self):
		customer = make_customer_with_login("properties-disabled@example.com", "Properties Disabled")
		kept = make_address(customer)
		frappe.db.set_value("Address", make_address(customer, "2 Old Road"), "disabled", 1)
		frappe.set_user("properties-disabled@example.com")
		self.assertEqual([p["id"] for p in get_properties()], [kept])

	def test_a_visit_shows_the_same_address_text_as_the_property(self):
		customer = make_customer_with_login("properties-visit@example.com", "Properties Visit")
		address = make_address(customer, "8 Oxford Road")
		frappe.db.set_value("Address", address, "address_line2", "Rosebank")
		self.assertEqual(get_property_text(address), "8 Oxford Road, Rosebank")

	def test_a_guest_is_refused(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_properties()
