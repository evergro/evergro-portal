"""Customer defaults (spec 046): the patches fill only empty values and are safe twice, the quick entry's address is a
Service address, and the setup guide step ticks only when every default is set."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.patches import seed_standard_terms, set_customer_defaults
from portal.services import customer_defaults as defaults
from portal.services import setup_guide

STEP = "Set customer defaults"


def run_patches() -> None:
	set_customer_defaults.execute()
	seed_standard_terms.execute()


class CustomerDefaultsCase(FrappeTestCase):
	"""Every change is undone through a savepoint, so the test site keeps its data."""

	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.savepoint("customer_defaults_test")
		self.company = defaults.get_default_company()

	def tearDown(self):
		frappe.db.rollback(save_point="customer_defaults_test")

	def clear_defaults(self) -> None:
		frappe.db.set_value("Company", self.company, {"payment_terms": None, "default_selling_terms": None})
		if frappe.db.exists("Customer Group", "Residential"):
			frappe.db.set_value(
				"Customer Group", "Residential", {"payment_terms": None, "default_price_list": None}
			)
		frappe.db.set_single_value("Selling Settings", "territory", "All Territories")
		frappe.db.set_single_value("Accounts Settings", "automatically_fetch_payment_terms", 0)
		for field in defaults.SETTINGS_DEFAULTS:
			frappe.db.set_single_value(defaults.SETTINGS, field, 0)
		frappe.db.delete(
			"Terms and Conditions",
			{"name": ["in", [defaults.QUOTATION_TERMS_NAME, defaults.INVOICE_TERMS_NAME]]},
		)


class TestPatches(CustomerDefaultsCase):
	def test_empty_values_get_the_production_defaults(self):
		self.clear_defaults()
		run_patches()
		self.assertEqual(
			frappe.db.get_value("Company", self.company, ["payment_terms", "default_selling_terms"]),
			(defaults.DUE_ON_RECEIPT, defaults.QUOTATION_TERMS_NAME),
		)
		self.assertEqual(
			frappe.db.get_value("Customer Group", "Residential", ["payment_terms", "default_price_list"]),
			(defaults.DUE_ON_RECEIPT, defaults.STANDARD_SELLING),
		)
		self.assertEqual(frappe.db.get_single_value("Selling Settings", "territory"), defaults.SOUTH_AFRICA)
		self.assertEqual(
			frappe.db.get_value("Territory", defaults.SOUTH_AFRICA, "parent_territory"), "All Territories"
		)
		self.assertEqual(
			frappe.db.get_single_value("Accounts Settings", "automatically_fetch_payment_terms"), 1
		)
		self.assertEqual(frappe.db.get_single_value(defaults.SETTINGS, "fortnightly_uplift_percent"), 30)
		self.assertEqual(
			frappe.db.get_single_value(defaults.SETTINGS, "weed_control_rate_per_square_metre"), 0.58
		)
		self.assertEqual(
			frappe.db.get_value("Terms and Conditions", defaults.INVOICE_TERMS_NAME, "terms"),
			defaults.INVOICE_TERMS,
		)
		self.assertEqual(
			frappe.db.get_value("Terms and Conditions", defaults.QUOTATION_TERMS_NAME, "terms"),
			defaults.get_quotation_terms(),
		)

	def test_due_on_receipt_is_the_whole_invoice_on_the_day(self):
		frappe.db.set_value("Company", self.company, "payment_terms", None)
		frappe.delete_doc("Payment Terms Template", defaults.DUE_ON_RECEIPT, force=True, ignore_missing=True)
		run_patches()
		terms = frappe.get_doc("Payment Terms Template", defaults.DUE_ON_RECEIPT).terms
		self.assertEqual(
			[(row.invoice_portion, row.due_date_based_on, row.credit_days) for row in terms],
			[(100, "Day(s) after invoice date", 0)],
		)

	def test_values_staff_set_are_never_overwritten(self):
		self.clear_defaults()
		frappe.db.set_value("Company", self.company, "payment_terms", "_Test Payment Term Template")
		frappe.db.set_value("Customer Group", "Residential", "default_price_list", "_Test Price List")
		frappe.db.set_single_value("Selling Settings", "territory", "Rest Of The World")
		frappe.db.set_single_value(defaults.SETTINGS, "fortnightly_uplift_percent", 12)
		frappe.db.set_single_value(defaults.SETTINGS, "weed_control_rate_per_square_metre", 1.5)
		frappe.get_doc(
			{
				"doctype": "Terms and Conditions",
				"title": defaults.INVOICE_TERMS_NAME,
				"terms": "<p>Staff text</p>",
			}
		).insert()
		run_patches()
		self.assertEqual(
			frappe.db.get_value("Company", self.company, "payment_terms"), "_Test Payment Term Template"
		)
		self.assertEqual(
			frappe.db.get_value("Customer Group", "Residential", "default_price_list"), "_Test Price List"
		)
		self.assertEqual(frappe.db.get_single_value("Selling Settings", "territory"), "Rest Of The World")
		self.assertEqual(frappe.db.get_single_value(defaults.SETTINGS, "fortnightly_uplift_percent"), 12)
		self.assertEqual(
			frappe.db.get_single_value(defaults.SETTINGS, "weed_control_rate_per_square_metre"), 1.5
		)
		self.assertEqual(
			frappe.db.get_value("Terms and Conditions", defaults.INVOICE_TERMS_NAME, "terms"),
			"<p>Staff text</p>",
		)

	def test_the_patches_are_safe_to_run_twice(self):
		self.clear_defaults()
		run_patches()
		run_patches()
		self.assertEqual(frappe.db.count("Payment Terms Template", {"name": defaults.DUE_ON_RECEIPT}), 1)
		self.assertEqual(frappe.db.count("Territory", {"name": defaults.SOUTH_AFRICA}), 1)
		self.assertEqual(frappe.db.count("Terms and Conditions", {"name": defaults.QUOTATION_TERMS_NAME}), 1)


class TestTestSetupKeepsDefaults(CustomerDefaultsCase):
	def test_the_root_groups_erpnext_sets_for_tests_are_put_back(self):
		root_group = frappe.db.get_value("Customer Group", {"is_group": 1, "parent_customer_group": ""})
		frappe.db.set_single_value("Selling Settings", "customer_group", root_group)
		frappe.db.set_single_value("Selling Settings", "territory", "All Territories")
		with patch("frappe.db.commit"):
			defaults.keep_defaults_after_test_setup()
		group = frappe.db.get_single_value("Selling Settings", "customer_group")
		self.assertNotEqual(group, root_group)
		self.assertFalse(frappe.db.get_value("Customer Group", group, "is_group"))
		self.assertNotEqual(frappe.db.get_single_value("Selling Settings", "territory"), "All Territories")


class TestQuickEntryAddress(CustomerDefaultsCase):
	def test_the_quick_entry_address_is_a_preferred_billing_service_address(self):
		customer = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": "Quick Entry Garden",
				"customer_type": "Individual",
				"customer_group": "Residential",
				"address_line1": "1 Quick Entry Road",
				"city": "Pretoria",
				"country": "South Africa",
			}
		).insert(ignore_permissions=True)
		address = frappe.db.get_value(
			"Address", customer.customer_primary_address, ["address_type", "is_primary_address"], as_dict=True
		)
		self.assertEqual((address.address_type, address.is_primary_address), ("Service", 1))

	def test_a_billing_address_added_later_stays_billing(self):
		customer = frappe.get_doc(
			{"doctype": "Customer", "customer_name": "Later Billing", "customer_group": "Residential"}
		).insert(ignore_permissions=True)
		address = frappe.get_doc(
			{
				"doctype": "Address",
				"address_type": "Billing",
				"address_line1": "2 Office Street",
				"city": "Pretoria",
				"country": "South Africa",
				"links": [{"link_doctype": "Customer", "link_name": customer.name}],
			}
		).insert(ignore_permissions=True)
		customer.save()
		self.assertEqual(frappe.db.get_value("Address", address.name, "address_type"), "Billing")


class TestSetupGuideStep(CustomerDefaultsCase):
	def test_the_step_ticks_only_when_every_default_is_set(self):
		self.clear_defaults()
		run_patches()
		self.assertTrue(defaults.has_customer_defaults())
		setup_guide.refresh()
		self.assertTrue(frappe.db.get_value("Onboarding Step", STEP, "is_complete"))
		for doctype, name, field, empty in (
			("Company", self.company, "default_selling_terms", None),
			("Customer Group", "Residential", "default_price_list", None),
			("Selling Settings", "Selling Settings", "territory", "All Territories"),
			("Accounts Settings", "Accounts Settings", "automatically_fetch_payment_terms", 0),
			(defaults.SETTINGS, defaults.SETTINGS, "weed_control_rate_per_square_metre", 0),
		):
			before = frappe.db.get_value(doctype, name, field)
			frappe.db.set_value(doctype, name, field, empty)
			self.assertFalse(defaults.has_customer_defaults(), field)
			frappe.db.set_value(doctype, name, field, before)
		self.assertTrue(defaults.has_customer_defaults())

	def test_a_zero_uplift_does_not_clear_the_step(self):
		self.clear_defaults()
		run_patches()
		frappe.db.set_single_value(defaults.SETTINGS, "fortnightly_uplift_percent", 0)
		self.assertTrue(defaults.has_customer_defaults())
