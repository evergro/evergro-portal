"""A customer's price for one property, and the Items sold (spec 070 Phase 1)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_months, nowdate

from portal.services import (
	offer_pricing,
	package_option_seed,
	package_options,
	package_price,
	pricing,
)
from portal.tests.package_utils import make_invoice, make_plan, make_property, setup_sold_items
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_offer_subscription import ZONE
from portal.tests.test_property_quotation import set_drawing
from portal.tests.visit_utils import make_address

PARTS = {"visit_amount": 1000, "referral_base": 800}
PREMIUM_WEEKLY = "PKG-YARD-PREMIUM-WEEKLY"


def set_price(customer: str, address: str, rate: float, **values) -> str:
	return package_price.set_price(PREMIUM_WEEKLY, customer, address, rate, **{**PARTS, **values})


def make_one_line_plan(customer: str, address: str) -> str:
	return make_plan(customer, address, [{"item_code": PREMIUM_WEEKLY, "qty": 1}])


class TestPackagePrice(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		use_notes_rates()
		setup_sold_items()

	def setUp(self):
		frappe.set_user("Administrator")

	def test_two_properties_of_one_customer_bill_their_own_prices(self):
		customer, first = make_property("Two A")
		second = make_address(customer, "Two B", "Other")
		set_drawing(second, 700, 150, 80)
		frappe.db.set_value("Address", second, "custom_route_zone", ZONE)
		set_price(customer, first, 1500)
		# The newer row of the same day, which the other property must not read
		set_price(customer, second, 2500)
		plans = [make_one_line_plan(customer, address) for address in (first, second)]
		lines = [make_invoice(plan).items[0] for plan in plans]
		self.assertEqual([(line.rate, line.price_list_rate) for line in lines], [(1500, 1500), (2500, 2500)])
		self.assertEqual([line.discount_amount for line in lines], [0, 0])

	def test_a_price_of_next_month_does_not_change_this_one(self):
		customer, address = make_property("Next month")
		set_price(customer, address, 1500)
		plan = make_one_line_plan(customer, address)
		set_price(customer, address, 1800, valid_from=add_months(nowdate(), 1))
		self.assertEqual(make_invoice(plan).items[0].rate, 1500)
		row = package_price.get(PREMIUM_WEEKLY, customer, address, add_months(nowdate(), 1))
		self.assertEqual(row.price_list_rate, 1800)

	def test_a_plan_with_no_price_bills_nothing_and_says_what_is_missing(self):
		customer, address = make_property("No price")
		plan = make_one_line_plan(customer, address)
		start = frappe.db.get_value("Subscription", plan, "current_invoice_start")
		with self.assertRaises(package_price.PackagePriceMissing) as error:
			make_invoice(plan)
		for part in (PREMIUM_WEEKLY, customer, address, str(start)):
			self.assertIn(part, str(error.exception))
		self.assertFalse(frappe.db.exists("Sales Invoice", {"subscription": plan}))

	def test_a_row_with_no_property_is_not_read_for_a_property(self):
		customer, address = make_property("Blank row")
		set_price(customer, None, 900)
		self.assertIsNone(package_price.find(PREMIUM_WEEKLY, customer, address))
		frappe.db.delete("Item Price", {"customer": customer, "item_code": PREMIUM_WEEKLY})

	def test_one_price_a_day_for_a_property(self):
		customer, address = make_property("Duplicate")
		name = set_price(customer, address, 1500)
		row = frappe.copy_doc(frappe.get_doc("Item Price", name))
		with self.assertRaises(frappe.ValidationError):
			row.insert()

	def test_the_same_day_is_corrected_until_an_invoice_used_it(self):
		customer, address = make_property("Correct")
		name = set_price(customer, address, 1500)
		self.assertEqual(set_price(customer, address, 1600), name)
		plan = make_one_line_plan(customer, address)
		invoice = make_invoice(plan)
		if invoice.docstatus == 0:
			invoice.submit()
		with self.assertRaises(package_price.PriceAlreadyBilled):
			package_price.set_price(
				PREMIUM_WEEKLY,
				customer,
				address,
				1700,
				valid_from=nowdate(),
				**PARTS,
			)

	def test_a_general_price_is_never_read_for_a_sold_item(self):
		customer, address = make_property("General")
		plan = frappe.db.get_value("Subscription Plan", {"item": PREMIUM_WEEKLY, "billing_interval": "Month"})
		frappe.get_doc(
			{
				"doctype": "Item Price",
				"item_code": PREMIUM_WEEKLY,
				"price_list": pricing.PRICE_LIST,
				"price_list_rate": 1,
				"uom": pricing.MONTH,
			}
		).insert()
		with self.assertRaises(package_price.PackagePriceMissing):
			pricing.get_plan_rate(plan, None, customer, address)


class TestSoldItems(FrappeTestCase):
	def setUp(self):
		use_notes_rates()

	def test_seeding_twice_makes_six_items_with_one_monthly_and_one_yearly_plan(self):
		package_option_seed.seed()
		package_option_seed.seed()
		items = [
			item for item in package_options.get_sold_items() if not package_options.is_hand_priced(item)
		]
		self.assertEqual(len(items), 6)
		for item in items:
			plans = frappe.get_all(
				"Subscription Plan",
				filters={"item": item},
				fields=["name", "billing_interval", "custom_visits_per_month"],
				order_by="billing_interval asc",
			)
			name = frappe.db.get_value("Item", item, "item_name")
			self.assertEqual([plan.name for plan in plans], [name, f"{name}, paid yearly"])
			self.assertEqual(
				{plan.custom_visits_per_month for plan in plans}, {4 if "-WEEKLY" in item else 2}
			)

	def test_the_offer_still_shows_three_packages(self):
		package_option_seed.seed()
		self.assertEqual(
			[row["name"] for row in offer_pricing.get_package_items()],
			["PKG-ESSENTIAL", "PKG-STANDARD", "PKG-PREMIUM"],
		)
