import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, nowdate

from portal.api.portal import get_properties, get_property, update_access_notes
from portal.patches.set_access_notes_limit import execute as set_access_notes_limit
from portal.services.properties import AccessNotesTooLong, get_property_text
from portal.services.serializers import get_visit_date_text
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

	def test_a_billing_address_is_not_listed_when_the_customer_has_another_kind(self):
		customer = make_customer_with_login("properties-billing@example.com", "Properties Billing")
		make_address(customer, "101 Stamvrug Street")
		home = make_address(customer, "8 Oxford Road", address_type="Shipping")
		frappe.set_user("properties-billing@example.com")
		self.assertEqual([p["id"] for p in get_properties()], [home])

	def test_a_billing_address_with_a_running_plan_is_still_listed(self):
		customer = make_customer_with_login("properties-billing-plan@example.com", "Properties Billing Plan")
		billing = make_address(customer, "101 Stamvrug Street")
		home = make_address(customer, "8 Oxford Road", address_type="Shipping")
		make_service_item("Test Property Lawn")
		plan = make_plan("Test Property Lawn R800", "Test Property Lawn", monthly_cost=800)
		make_subscription(customer, plan, service_address=billing)
		frappe.set_user("properties-billing-plan@example.com")
		self.assertEqual([p["id"] for p in get_properties()], [billing, home])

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
		(plan,) = self.open("detail-one@example.com", address)["plans"]
		self.assertEqual(sorted(plan), sorted(get_type_keys("PropertyPlan")))
		self.assertEqual(
			(plan["name"], plan["frequency"], plan["status"]), ("Test Detail Weekly R800", "Weekly", "Active")
		)
		# What the customer pays per visit is not sent to the portal
		self.assertNotIn("pricePerVisit", plan)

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

	def test_the_same_plan_twice_shows_twice_with_their_own_status(self):
		customer, address = self.make_property("detail-twice@example.com")
		make_subscription(customer, self.weekly, service_address=address)
		unpaid = make_subscription(customer, self.weekly, service_address=address)
		frappe.db.set_value("Subscription", unpaid, "status", "Unpaid")
		plans = self.open("detail-twice@example.com", address)["plans"]
		self.assertEqual([plan["status"] for plan in plans], ["Active", "Unpaid"])
		self.assertEqual(len({plan["id"] for plan in plans}), 2)

	def test_trialling_past_due_and_unpaid_plans_are_shown(self):
		customer, address = self.make_property("detail-statuses@example.com")
		for status in ("Trialling", "Past Due Date", "Unpaid"):
			frappe.db.set_value(
				"Subscription",
				make_subscription(customer, self.weekly, service_address=address),
				"status",
				status,
			)
		plans = self.open("detail-statuses@example.com", address)["plans"]
		self.assertEqual(sorted(plan["status"] for plan in plans), ["Past Due Date", "Trialling", "Unpaid"])

	def test_frequency_follows_the_visits_a_month(self):
		customer, address = self.make_property("detail-frequency@example.com")
		for plan in (self.fortnightly, self.monthly, self.three):
			make_subscription(customer, plan, service_address=address)
		plans = self.open("detail-frequency@example.com", address)["plans"]
		self.assertEqual(
			[plan["frequency"] for plan in plans], ["Every 2 weeks", "Monthly", "3 visits a month"]
		)

	def test_an_old_plan_saved_without_visits_a_month_shows_no_frequency(self):
		customer, address = self.make_property("detail-unset@example.com")
		plan = make_plan("Test Detail Old R25", "Test Detail Lawn", 25, visits_per_month=4)
		make_subscription(customer, plan, service_address=address)
		# Saved before visits a month was required, so straight into the database
		frappe.db.set_value("Subscription Plan", plan, "custom_visits_per_month", 0)
		frappe.clear_document_cache("Subscription Plan", plan)
		(shown,) = self.open("detail-unset@example.com", address)["plans"]
		self.assertEqual((shown["name"], shown["frequency"]), ("Test Detail Old R25", None))

	def test_the_last_visit_is_the_latest_completed_one_at_this_address(self):
		customer, address = self.make_property("detail-visit@example.com")
		make_visit(customer, address, scheduled_date=add_days(nowdate(), -14), status="Completed")
		make_visit(customer, address, scheduled_date=add_days(nowdate(), -7), status="Completed")
		make_visit(customer, address, scheduled_date=add_days(nowdate(), -3), status="Skipped", reason="Rain")
		make_visit(
			customer, make_address(customer, "8 Oxford Road"), scheduled_date=nowdate(), status="Completed"
		)
		last = self.open("detail-visit@example.com", address)["lastVisit"]
		self.assertEqual(last, get_visit_date_text(getdate(add_days(nowdate(), -7))))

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


class TestAccessNotes(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def make_property(self, email: str) -> str:
		return make_address(make_customer_with_login(email, f"Notes {email.split('@')[0]}"))

	def test_the_customer_saves_access_notes(self):
		address = self.make_property("notes-save@example.com")
		frappe.set_user("notes-save@example.com")
		saved = update_access_notes(address, "  Gate code 4521.\nThe dog is friendly.  ")
		self.assertEqual(saved["accessNotes"], "Gate code 4521.\nThe dog is friendly.")
		self.assertEqual(get_property(address)["accessNotes"], "Gate code 4521.\nThe dog is friendly.")

	def test_empty_notes_clear_them(self):
		address = self.make_property("notes-clear@example.com")
		frappe.db.set_value("Address", address, "custom_access_notes", "Old notes")
		frappe.set_user("notes-clear@example.com")
		self.assertIsNone(update_access_notes(address, "   ")["accessNotes"])
		self.assertIsNone(frappe.db.get_value("Address", address, "custom_access_notes"))

	def test_notes_longer_than_the_setting_are_refused(self):
		address = self.make_property("notes-long@example.com")
		limit = frappe.get_single("Evergro Portal Settings").max_access_notes_length
		frappe.set_user("notes-long@example.com")
		self.assertEqual(len(update_access_notes(address, "x" * limit)["accessNotes"]), limit)
		with self.assertRaises(AccessNotesTooLong):
			update_access_notes(address, "x" * (limit + 1))

	def test_html_is_cleaned(self):
		address = self.make_property("notes-html@example.com")
		frappe.set_user("notes-html@example.com")
		saved = update_access_notes(address, 'Gate <script>alert("x")</script>code')
		self.assertNotIn("<script>", saved["accessNotes"])

	def test_another_customers_property_is_refused(self):
		self.make_property("notes-mine@example.com")
		their_address = self.make_property("notes-theirs@example.com")
		frappe.set_user("notes-mine@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			update_access_notes(their_address, "Mine now")
		frappe.set_user("Administrator")
		self.assertIsNone(frappe.db.get_value("Address", their_address, "custom_access_notes"))

	def test_it_only_accepts_post(self):
		self.assertEqual(frappe.allowed_http_methods_for_whitelisted_func[update_access_notes], ["POST"])


class TestAccessNotesLimitPatch(FrappeTestCase):
	def test_saved_settings_get_the_default_limit_and_a_second_run_keeps_it(self):
		frappe.db.set_single_value("Evergro Portal Settings", "max_profile_picture_mb", 5)
		frappe.db.set_single_value("Evergro Portal Settings", "max_access_notes_length", 0)
		set_access_notes_limit()
		self.assertEqual(
			frappe.db.get_single_value("Evergro Portal Settings", "max_access_notes_length"), 500
		)
		frappe.db.set_single_value("Evergro Portal Settings", "max_access_notes_length", 800)
		set_access_notes_limit()
		self.assertEqual(
			frappe.db.get_single_value("Evergro Portal Settings", "max_access_notes_length"), 800
		)


class TestVisitsPerMonthRequired(FrappeTestCase):
	def test_a_plan_needs_at_least_one_visit_a_month(self):
		make_service_item("Test Required Lawn")
		for visits in (0, None):
			with (
				self.subTest(visits=visits),
				self.assertRaisesRegex(frappe.ValidationError, "Visits per month"),
			):
				make_plan(f"Test Required {visits}", "Test Required Lawn", 100, visits_per_month=visits)

	def test_the_field_is_required_in_desk(self):
		self.assertTrue(frappe.get_meta("Subscription Plan").get_field("custom_visits_per_month").reqd)
