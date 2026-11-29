import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, nowdate

from portal.api.portal import get_properties, get_property
from portal.services.properties import get_property_text
from portal.tests.utils import get_type_keys, make_customer_with_login
from portal.tests.visit_utils import make_address, make_plan, make_service_item, make_subscription, make_visit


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


class TestPropertyDetail(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_service_item("Test Detail Lawn")
		cls.weekly = make_plan(
			"Test Detail Weekly R800", "Test Detail Lawn", monthly_cost=800, visits_per_month=4
		)
		cls.fortnightly = make_plan(
			"Test Detail Fortnightly R500", "Test Detail Lawn", 500, visits_per_month=2
		)
		cls.monthly = make_plan("Test Detail Monthly R300", "Test Detail Lawn", 300, visits_per_month=1)
		cls.three = make_plan("Test Detail Three R900", "Test Detail Lawn", 900, visits_per_month=3)
		cls.unset = make_plan("Test Detail Unset R25", "Test Detail Lawn", 25, visits_per_month=0)

	def tearDown(self):
		frappe.set_user("Administrator")

	def make_property(self, email: str) -> tuple[str, str]:
		customer = make_customer_with_login(email, f"Detail {email.split('@')[0]}")
		return customer, make_address(customer)

	def open(self, email: str, address: str) -> dict:
		frappe.set_user(email)
		return get_property(address)

	def test_a_property_shows_its_plan(self):
		customer, address = self.make_property("detail-one@example.com")
		make_subscription(customer, self.weekly, service_address=address)
		plans = self.open("detail-one@example.com", address)["plans"]
		self.assertEqual(
			plans, [{"name": "Test Detail Weekly R800", "frequency": "Weekly", "pricePerVisit": 200.0}]
		)

	def test_a_property_shows_every_running_plan(self):
		customer, address = self.make_property("detail-two@example.com")
		make_subscription(customer, self.weekly, service_address=address)
		make_subscription(customer, self.monthly, service_address=address)
		plans = self.open("detail-two@example.com", address)["plans"]
		self.assertEqual(
			[plan["name"] for plan in plans], ["Test Detail Weekly R800", "Test Detail Monthly R300"]
		)

	def test_a_property_without_a_plan_has_an_empty_list(self):
		customer, address = self.make_property("detail-none@example.com")
		make_subscription(customer, self.weekly)  # A plan with no service address is on no property
		self.assertEqual(self.open("detail-none@example.com", address)["plans"], [])

	def test_a_cancelled_plan_is_not_shown(self):
		customer, address = self.make_property("detail-cancelled@example.com")
		subscription = make_subscription(customer, self.weekly, service_address=address)
		frappe.get_doc("Subscription", subscription).cancel_subscription()
		self.assertEqual(self.open("detail-cancelled@example.com", address)["plans"], [])

	def test_a_plan_on_another_property_is_not_shown(self):
		customer, address = self.make_property("detail-elsewhere@example.com")
		make_subscription(customer, self.weekly, service_address=make_address(customer, "8 Oxford Road"))
		self.assertEqual(self.open("detail-elsewhere@example.com", address)["plans"], [])

	def test_frequency_and_price_per_visit_follow_the_visits_a_month(self):
		customer, address = self.make_property("detail-frequency@example.com")
		for plan in (self.fortnightly, self.monthly, self.three):
			make_subscription(customer, plan, service_address=address)
		plans = self.open("detail-frequency@example.com", address)["plans"]
		self.assertEqual(
			[(plan["frequency"], plan["pricePerVisit"]) for plan in plans],
			[("Every 2 weeks", 250.0), ("Monthly", 300.0), ("3 visits a month", 300.0)],
		)

	def test_the_price_per_visit_counts_the_quantity(self):
		customer, address = self.make_property("detail-quantity@example.com")
		make_subscription(customer, self.weekly, qty=2, service_address=address)
		self.assertEqual(
			self.open("detail-quantity@example.com", address)["plans"][0]["pricePerVisit"], 400.0
		)

	def test_a_plan_without_visits_a_month_shows_only_its_name(self):
		customer, address = self.make_property("detail-unset@example.com")
		make_subscription(customer, self.unset, service_address=address)
		plans = self.open("detail-unset@example.com", address)["plans"]
		self.assertEqual(plans, [{"name": "Test Detail Unset R25", "frequency": None, "pricePerVisit": None}])

	def test_the_last_visit_is_the_latest_completed_one_at_this_address(self):
		customer, address = self.make_property("detail-visit@example.com")
		make_visit(customer, address, scheduled_date=add_days(nowdate(), -14), status="Completed")
		make_visit(customer, address, scheduled_date=add_days(nowdate(), -7), status="Completed")
		make_visit(customer, address, scheduled_date=add_days(nowdate(), -3), status="Skipped", reason="Rain")
		make_visit(
			customer, make_address(customer, "8 Oxford Road"), scheduled_date=nowdate(), status="Completed"
		)
		last = self.open("detail-visit@example.com", address)["lastVisit"]
		self.assertEqual(last, getdate(add_days(nowdate(), -7)).strftime("%d %B %Y"))

	def test_no_completed_visit_gives_no_last_visit(self):
		customer, address = self.make_property("detail-novisit@example.com")
		make_visit(customer, address, status="Upcoming")
		self.assertIsNone(self.open("detail-novisit@example.com", address)["lastVisit"])

	def test_the_access_notes_and_a_private_photo_are_shown(self):
		_customer, address = self.make_property("detail-notes@example.com")
		frappe.db.set_value(
			"Address",
			address,
			{"custom_access_notes": "Gate code 1234", "image": "/private/files/garden.png"},
		)
		shown = self.open("detail-notes@example.com", address)
		self.assertEqual(shown["accessNotes"], "Gate code 1234")
		self.assertIn("get_private_image?doctype=Address&name=", shown["photo"])

	def test_another_customers_property_is_not_found(self):
		self.make_property("detail-mine@example.com")
		_theirs, their_address = self.make_property("detail-theirs@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			self.open("detail-mine@example.com", their_address)

	def test_a_missing_or_disabled_property_is_not_found(self):
		_customer, address = self.make_property("detail-missing@example.com")
		frappe.db.set_value("Address", address, "disabled", 1)
		for property_id in (address, "No Such Address", ""):
			with self.assertRaises(frappe.DoesNotExistError):
				self.open("detail-missing@example.com", property_id)
