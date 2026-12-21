"""One plan in plain words for the customer, never a lawn slice or an internal plan name (owner, 2026-12-21)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import service_names
from portal.services.properties import get_property
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_plan, make_service_item, make_subscription

EMAIL = "service-names@example.com"
WEED = "SRV-PAVE-WEED-ADDON"


def make_line(item_code: str, amount: float) -> dict:
	item_name = frappe.db.get_value("Item", item_code, "item_name")
	return {"item_code": item_code, "item_name": item_name, "qty": 1, "rate": amount, "amount": amount}


class TestServiceNames(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		make_service_item("SRV-MAINT-WEEKLY")
		make_service_item("SRV-MAINT-ESTATE")
		make_service_item("SRV-MAINT-PROP-WEEKLY")
		self.customer = make_customer_with_login(EMAIL, "Service Names")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_an_old_plan_and_its_add_on_read_as_one_plan_each(self):
		address = make_address(self.customer, "3 Plain Words Road")
		frappe.db.delete("Subscription", {"custom_service_address": address})
		weekly = make_plan("Weekly Yard Maintenance - 800", "SRV-MAINT-WEEKLY", 800)
		weed = make_plan("Test Weed Add On", WEED, 100, visits_per_month=1)
		name = make_subscription(self.customer, weekly, service_address=address)
		subscription = frappe.get_doc("Subscription", name)
		subscription.append("plans", {"plan": weed, "qty": 1})
		subscription.save(ignore_permissions=True)
		frappe.set_user(EMAIL)
		plans = get_property(address, self.customer)["plans"]
		self.assertEqual(
			[(plan["name"], plan["frequency"]) for plan in plans],
			[("Standard yard maintenance", "Weekly"), ("Hard surface weed control", "Monthly")],
		)

	def test_each_kind_of_old_item_has_a_plain_name(self):
		self.assertEqual(service_names.get_service_label("SRV-MAINT-ESTATE"), "Estate maintenance")
		self.assertEqual(
			service_names.get_service_label("SRV-MAINT-PROP-WEEKLY"), "Standard property maintenance"
		)
		self.assertEqual(service_names.get_item_label("PKG-PREMIUM"), "Premium yard maintenance")

	def test_an_order_takes_how_often_from_the_package_quantity(self):
		line = {**make_line("PKG-STANDARD", 800), "qty": 4}
		order = frappe.get_doc({"doctype": "Sales Order", "items": [line]})
		(shown,) = service_names.get_customer_lines(order)
		self.assertEqual(shown.item_name, "Standard yard maintenance, weekly")

	def test_a_package_invoice_is_one_line_and_the_stored_lines_stay(self):
		invoice = frappe.get_doc(
			{
				"doctype": "Sales Invoice",
				"items": [
					make_line("PKG-STANDARD", 0),
					make_line("SVC-LAWN-SM", 500),
					make_line("SVC-PAVE", 100),
					make_line(WEED, 116),
				],
			}
		)
		stored = list(invoice.items)
		lines = service_names.get_customer_lines(invoice)
		self.assertEqual(
			[(line.item_name, line.amount) for line in lines],
			[("Standard yard maintenance", 600), (service_names.get_item_label(WEED), 116)],
		)
		self.assertEqual([row.item_code for row in stored], ["PKG-STANDARD", "SVC-LAWN-SM", "SVC-PAVE", WEED])

	def test_a_name_that_stands_alone_says_how_often(self):
		customer = self.customer
		address = make_address(customer, "4 Plain Words Road")
		plan = make_plan("Test Biweekly Yard 500", "SRV-MAINT-WEEKLY", 500, visits_per_month=2)
		subscription = make_subscription(customer, plan, service_address=address)
		invoice = frappe.get_doc(
			{
				"doctype": "Sales Invoice",
				"subscription": subscription,
				"items": [make_line("SRV-MAINT-WEEKLY", 500)],
			}
		)
		(line,) = service_names.get_customer_lines(invoice)
		self.assertEqual(line.item_name, "Standard yard maintenance, biweekly")

	def test_an_item_with_its_own_name_is_left_alone(self):
		make_service_item("Test Names Mulch")
		invoice = frappe.get_doc({"doctype": "Sales Invoice", "items": [make_line("Test Names Mulch", 90)]})
		self.assertEqual(service_names.get_customer_lines(invoice), invoice.items)

	def test_the_add_on_suffix_is_dropped_with_or_without_a_dash(self):
		suffix = service_names.ADD_ON_SUFFIX
		self.assertEqual(suffix.sub("", "Standard Weed Control Add On"), "Standard Weed Control")
		self.assertEqual(suffix.sub("", "Weekly Dog Poop Scoop - Monthly Add-On"), "Weekly Dog Poop Scoop")
