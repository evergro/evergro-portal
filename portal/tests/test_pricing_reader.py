"""One reader of a selling price (spec 028 Decision 3): the stock unit, the dates, and the once-off add-on."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.services import area_rates, offer_catalogue, offer_pricing, pricing
from portal.tests.test_offer_pricing import get_package, use_notes_rates
from portal.tests.utils import make_customer_with_login

ITEM = "_Test Pricing Reader Item"


def make_item(unit: str = "Nos", purpose: str = "") -> str:
	"""One test item for each stock unit, since a unit an Item Price uses cannot change."""
	offer_catalogue.make_uom(pricing.MONTH)
	code = f"{ITEM} {unit}{purpose}"
	if not frappe.db.exists("Item", code):
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": code,
				"item_name": code,
				"item_group": "Services",
				"stock_uom": unit,
				"is_stock_item": 0,
			}
		).insert(ignore_permissions=True)
	frappe.db.delete("Item Price", {"item_code": code})
	return code


def add_price(code: str, rate: float, uom: str, **dates) -> None:
	if not frappe.db.exists("UOM Conversion Detail", {"parent": code, "uom": uom}):
		item = frappe.get_doc("Item", code)
		item.append("uoms", {"uom": uom, "conversion_factor": 1})
		item.save(ignore_permissions=True)
	frappe.get_doc(
		{
			"doctype": "Item Price",
			"item_code": code,
			"price_list": pricing.PRICE_LIST,
			"price_list_rate": rate,
			"uom": uom,
			"currency": "ZAR",
			"selling": 1,
			**dates,
		}
	).insert(ignore_permissions=True)


def make_price_customer() -> str:
	return make_customer_with_login("price-reader@example.com")


def make_plan(item: str) -> str:
	name = f"{item} plan"
	if not frappe.db.exists("Subscription Plan", name):
		frappe.get_doc(
			{
				"doctype": "Subscription Plan",
				"plan_name": name,
				"item": item,
				"price_determination": "Based On Price List",
				"price_list": pricing.PRICE_LIST,
				"currency": "ZAR",
				"billing_interval": "Month",
				"billing_interval_count": 1,
				"custom_visits_per_month": 1,
			}
		).insert(ignore_permissions=True)
	return name


class TestSellingRate(FrappeTestCase):
	def test_the_price_in_the_stock_unit_wins_over_another_unit(self):
		item = make_item(pricing.MONTH)
		add_price(item, 0.58, "Square Meter", valid_from=add_days(nowdate(), -10))
		add_price(item, 60, pricing.MONTH, valid_from=add_days(nowdate(), -20))
		self.assertEqual(pricing.get_selling_rate(item), 60)

	def test_no_price_in_the_stock_unit_is_no_price(self):
		item = make_item(pricing.MONTH)
		add_price(item, 0.58, "Square Meter")
		self.assertIsNone(pricing.get_selling_rate(item))

	def test_a_future_price_waits_for_its_date_and_an_ended_one_stops(self):
		item = make_item()
		add_price(item, 100, "Nos", valid_from=add_days(nowdate(), -30), valid_upto=add_days(nowdate(), 9))
		add_price(item, 120, "Nos", valid_from=add_days(nowdate(), 10))
		self.assertEqual(pricing.get_selling_rate(item), 100)
		self.assertEqual(pricing.get_selling_rate(item, add_days(nowdate(), 10)), 120)
		self.assertIsNone(pricing.get_selling_rate(item, add_days(nowdate(), -31)))


class TestCustomerPrices(FrappeTestCase):
	"""Spec 070: a price that names a customer is that customer's alone, never everyone's."""

	def test_a_newer_customer_price_is_not_read_as_the_price(self):
		item = make_item()
		add_price(item, 100, "Nos", valid_from=add_days(nowdate(), -30))
		add_price(item, 9.99, "Nos", valid_from=add_days(nowdate(), -1), customer=make_price_customer())
		self.assertEqual(pricing.get_selling_rate(item), 100)

	def test_an_item_with_only_a_customer_price_has_no_price(self):
		item = make_item()
		add_price(item, 9.99, "Nos", customer=make_price_customer())
		self.assertIsNone(pricing.get_selling_rate(item))
		plan = make_plan(item)
		# As an item with no price at all: 0, not None, which would leave the invoice with ERPNext's first Item Price
		self.assertEqual(pricing.get_plan_rate(plan), 0)

	def test_a_plan_bills_the_customer_their_own_price_and_nobody_else(self):
		"""A plan from before the packages, on a price that names its customer (found on a copy of production)."""
		item = make_item()
		customer = make_price_customer()
		add_price(item, 100, "Nos", valid_from=add_days(nowdate(), -30))
		add_price(item, 105, "Nos", valid_from=add_days(nowdate(), 5), customer=customer)
		plan = make_plan(item)
		self.assertEqual(pricing.get_plan_rate(plan, nowdate(), customer), 100)
		self.assertEqual(pricing.get_plan_rate(plan, add_days(nowdate(), 5), customer), 105)
		self.assertEqual(pricing.get_billed_rate(plan, 1, customer, add_days(nowdate(), 5)), 105)
		other = make_customer_with_login("other-price-reader@example.com")
		self.assertEqual(pricing.get_plan_rate(plan, add_days(nowdate(), 5), other), 100)

	def test_a_plan_on_a_price_list_that_holds_only_the_customers_price_bills_it(self):
		item = make_item()
		customer = make_price_customer()
		add_price(item, 25503.24, "Nos", customer=customer)
		self.assertEqual(pricing.get_plan_rate(make_plan(item), nowdate(), customer), 25503.24)


class TestWholeSquareMetres(FrappeTestCase):
	def setUp(self):
		use_notes_rates()

	def test_the_worked_example_is_unchanged(self):
		areas = {"Lawn": 700, "Paving": 150, "Garden beds": 80}
		self.assertEqual(get_package(areas, "PKG-ESSENTIAL")["perVisit"], 435)
		self.assertEqual(get_package(areas, "PKG-STANDARD")["perVisit"], 560.30)
		self.assertEqual(get_package(areas, "PKG-PREMIUM")["perMonth"], 2456)

	def test_a_part_of_a_square_metre_rounds_to_the_nearest_whole_one(self):
		lines = get_package({"Lawn": 150.6, "Paving": 0, "Garden beds": 0}, "PKG-ESSENTIAL")["lines"]
		self.assertEqual([(line["item"], line["quantity"]) for line in lines], [("SVC-LAWN-SM", 151)])
		self.assertEqual(area_rates.get_whole_area(150.4), 150)


class TestAddOnPrices(FrappeTestCase):
	"""Found on dev (spec 040): the clean-up read "R650 a month" though it is done once."""

	def setUp(self):
		use_notes_rates()

	def test_the_clean_up_is_a_once_off_price(self):
		add_ons = {row["id"]: row for row in offer_pricing.get_add_ons()}
		self.assertEqual((add_ons["SRV-CLEANUP"]["onceOff"], add_ons["SRV-CLEANUP"]["perMonth"]), (650, None))

	def test_a_monthly_add_on_is_a_price_a_month(self):
		add_ons = {row["id"]: row for row in offer_pricing.get_add_ons()}
		poop = add_ons["SRV-POOP-SCOOP-ADDON"]
		self.assertEqual((poop["perMonth"], poop["onceOff"]), (250, None))

	def test_the_seed_moves_an_unsold_monthly_add_on_from_nos_to_month_with_its_price(self):
		# A test item stands in for an add-on an early seed made in Nos: the real ones have plans by now
		frappe.db.delete("Item Price", {"item_code": f"{ITEM} Nos moved"})
		frappe.delete_doc("Item", f"{ITEM} Nos moved", force=True, ignore_missing=True)
		code = make_item(purpose=" moved")
		add_price(code, 250, "Nos")
		with patch.object(offer_catalogue, "MONTHLY_ADD_ONS", [code]):
			offer_catalogue.set_monthly_units()
		self.assertEqual(frappe.db.get_value("Item", code, "stock_uom"), pricing.MONTH)
		self.assertEqual(pricing.get_selling_rate(code), 250)

	def test_a_sold_add_on_keeps_its_unit(self):
		code = make_item(purpose=" sold")
		offer_catalogue.make_uom(pricing.MONTH)
		with patch.object(offer_catalogue, "has_sales", return_value=True):
			with patch.object(offer_catalogue, "MONTHLY_ADD_ONS", [code]):
				offer_catalogue.set_monthly_units()
		self.assertEqual(frappe.db.get_value("Item", code, "stock_uom"), "Nos")
