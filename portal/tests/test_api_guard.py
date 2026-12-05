import inspect

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import portal as portal_api
from portal.tests.payment_utils import make_invoice
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_visit

# Every method that takes a record name, id or customer needs a cross-customer test below.
# A new method with such an argument fails test_every_record_argument_has_an_ownership_test until one is added.
OWNERSHIP_TESTED = {
	"get_private_image",
	"download_invoice",
	"start_invoice_payment",
	"switch_customer",
	"get_visit",
	"get_property",
	"update_access_notes",
	"set_property_location",
	"start_property_plan",
	# test_member_offer_plans.TestFreeAddOn.test_another_customers_property_is_refused (spec 033)
	"get_member_offer_preview",
	"respond_to_member_offer",
	# test_visit_changes.TestVisitChanges.test_another_customers_visit_is_not_found (spec 042)
	"skip_visit",
	"request_reschedule",
	# test_customer_notifications.TestCustomerNotifications.test_another_users_row_is_refused (spec 044)
	"mark_notification_read",
	# test_quote_page.TestPortalQuote.test_another_customer_is_refused_every_action (spec 050)
	"get_quote",
	"accept_quote",
	"pay_quote",
	"decline_quote",
	"reopen_quote",
	"dismiss_quote_card",
}
RECORD_ARGUMENTS = {"name", "id", "customer", "invoice"}


def is_record_argument(argument: str) -> bool:
	return argument in RECORD_ARGUMENTS or argument.endswith("_id")


def get_portal_methods() -> dict:
	return {
		name: function
		for name, function in inspect.getmembers(portal_api, inspect.isfunction)
		if function.__module__ == portal_api.__name__ and function in frappe.whitelisted
	}


SAMPLE_VALUES = {int: 1, dict: {}}


def make_arguments(function) -> dict:
	return {
		name: SAMPLE_VALUES.get(parameter.annotation, "x")
		for name, parameter in inspect.signature(function).parameters.items()
		if parameter.default is inspect.Parameter.empty
	}


class TestApiGuard(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_the_walk_finds_the_methods(self):
		self.assertIn("get_profile", get_portal_methods())

	def test_no_method_allows_guests(self):
		for name, function in get_portal_methods().items():
			self.assertNotIn(function, frappe.guest_methods, f"{name} is whitelisted with allow_guest")

	def test_every_method_refuses_a_guest(self):
		frappe.set_user("Guest")
		for name, function in get_portal_methods().items():
			with self.subTest(method=name), self.assertRaises(frappe.PermissionError):
				function(**make_arguments(function))

	def test_every_record_argument_has_an_ownership_test(self):
		with_record_argument = {
			name
			for name, function in get_portal_methods().items()
			if any(is_record_argument(argument) for argument in inspect.signature(function).parameters)
		}
		self.assertEqual(with_record_argument, OWNERSHIP_TESTED)


class TestOwnership(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		# Once for the class: the database is rolled back per class, not per test
		cls.mine = make_customer_with_login("owner-mine@example.com", "Owner Mine")
		cls.theirs = make_customer_with_login("owner-theirs@example.com", "Owner Theirs")
		cls.their_invoice = make_invoice(cls.theirs, 300)

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_download_invoice_says_not_found_for_their_invoice(self):
		frappe.set_user("owner-mine@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			portal_api.download_invoice(self.their_invoice)

	def test_start_invoice_payment_says_not_found_for_their_invoice(self):
		frappe.set_user("owner-mine@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			portal_api.start_invoice_payment(self.their_invoice)
		self.assertFalse(frappe.db.exists("Payment Request", {"reference_name": self.their_invoice}))

	def test_get_private_image_says_not_found_for_their_user_photo(self):
		frappe.set_user("owner-mine@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			portal_api.get_private_image("User", "owner-theirs@example.com")

	def test_get_private_image_does_not_serve_other_doctypes(self):
		frappe.set_user("owner-mine@example.com")
		with self.assertRaises(frappe.PermissionError):
			portal_api.get_private_image("Contact", "anything")

	def test_get_private_image_says_not_found_for_their_address(self):
		frappe.set_user("owner-mine@example.com")
		address = frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": "Theirs",
				"address_type": "Billing",
				"address_line1": "1 Test Street",
				"city": "Johannesburg",
				"country": "South Africa",
				"links": [{"link_doctype": "Customer", "link_name": self.theirs}],
			}
		).insert(ignore_permissions=True)
		with self.assertRaises(frappe.DoesNotExistError):
			portal_api.get_private_image("Address", address.name)

	def test_switch_customer_says_not_found_for_their_customer(self):
		frappe.set_user("owner-mine@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			portal_api.switch_customer(self.theirs)

	def test_get_visit_says_not_found_for_their_visit(self):
		their_visit = make_visit(self.theirs, make_address(self.theirs))
		frappe.set_user("owner-mine@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			portal_api.get_visit(their_visit.name)

	def test_get_property_says_not_found_for_their_property(self):
		their_address = make_address(self.theirs)
		frappe.set_user("owner-mine@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			portal_api.get_property(their_address)

	def test_update_access_notes_says_not_found_for_their_property(self):
		their_address = make_address(self.theirs)
		frappe.set_user("owner-mine@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			portal_api.update_access_notes(their_address, "Mine now")
		self.assertIsNone(frappe.db.get_value("Address", their_address, "custom_access_notes"))
