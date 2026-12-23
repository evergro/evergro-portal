"""Business packages, priced by hand, and plans from before the packages (spec 070 Phase 7)."""

from unittest.mock import patch

import frappe
from frappe.utils import add_months, nowdate

from portal.api import staff
from portal.services import (
	birthday_month,
	custom_price,
	offer_pricing,
	package_migration,
	package_option_seed,
	package_options,
	package_price,
	plan_figures,
	quote_link,
	rate_card,
	service_names,
)
from portal.tests.package_utils import make_invoice, make_property
from portal.tests.test_one_line_quote import STANDARD_WEEKLY, accept
from portal.tests.test_package_migration import MigrationCase
from portal.tests.test_property_quotation import set_drawing
from portal.tests.visit_utils import make_plan, make_service_item, make_subscription

ITEM = "PKG-PROPERTY-STANDARD-WEEKLY"
YARD = "PKG-YARD-STANDARD-WEEKLY"
LEGACY = "SRV-MAINT-WEEKLY"
ESTATE = "SRV-MAINT-ESTATE"
WEED = "SRV-PAVE-WEED-ADDON"
MAPPING = package_migration.MAPPING


class PropertyCase(MigrationCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		package_option_seed.seed_property_packages()
		make_service_item(LEGACY)
		make_service_item(ESTATE)


class TestBusinessPackages(PropertyCase):
	def quote(self, options: list[dict]):
		customer, address = make_property("1 Business Park", "business@example.com")
		quotation = frappe.get_doc(
			"Quotation", staff.make_quick_quote(address, options, "Agreed at the visit")
		)
		quotation.valid_till = add_months(nowdate(), 1)
		quotation.submit()
		return customer, address, quotation

	def test_the_seed_is_safe_twice_and_the_yard_stays_the_offer(self):
		count = len(package_options.get_options())
		package_option_seed.seed_property_packages()
		package_option_seed.seed()
		self.assertEqual(len(package_options.get_options()), count)
		self.assertEqual(package_options.get_sold_item("PKG-STANDARD", "Weekly"), YARD)
		self.assertTrue(package_options.is_hand_priced(ITEM))
		self.assertEqual(frappe.db.count("Subscription Plan", {"item": ITEM, "billing_interval": "Month"}), 1)

	def test_the_offer_and_the_rate_card_leave_them_out(self):
		packages = offer_pricing.get_packages({"lawn": 500, "hardSurfaces": 0, "beds": 0}, "Weekly")
		names = {item["name"] for item in offer_pricing.get_package_items()}
		self.assertFalse([name for name in names if name.startswith("PKG-PROPERTY")])
		self.assertFalse([row["id"] for row in packages if row["id"].startswith("PKG-PROPERTY")])
		_customer, address = make_property("2 Business Park", "business@example.com")
		self.assertIsNone(rate_card.get_rate(address, ITEM))
		self.assertTrue(rate_card.get_rate(address, YARD))

	def test_a_quick_quote_sells_one_from_the_quote_to_the_invoice(self):
		customer, address, quotation = self.quote([{"item": ITEM, "price": 4200}])
		line = quote_link.serialize_quote(quotation)
		self.assertIn("Standard Property Maintenance - Weekly", str(line))
		self.assertNotIn("Yard Maintenance", str(line))
		accept(quotation.name, [STANDARD_WEEKLY])
		name = frappe.db.get_value("Quotation", quotation.name, "custom_subscription")
		self.assertEqual(package_price.get(ITEM, customer, address).custom_price_source, "Custom")
		invoice = make_invoice(name)
		self.assertEqual([(row.item_code, row.rate) for row in invoice.items], [(ITEM, 4200)])
		(shown,) = service_names.get_customer_lines(invoice)
		self.assertEqual(shown.item_name, "Standard property maintenance, weekly")
		with self.assertRaisesRegex(frappe.ValidationError, "no rate card"):
			custom_price.return_to_rate_card(frappe.get_doc("Subscription", name))

	def test_the_yard_and_the_property_at_one_frequency_are_not_offered_together(self):
		with self.assertRaisesRegex(frappe.ValidationError, "not both"):
			self.quote([{"item": ITEM, "price": 4200}, {"item": YARD, "price": 1800}])

	def test_premium_for_a_business_has_no_birthday_month(self):
		for item, expected in (("PKG-PROPERTY-PREMIUM-WEEKLY", False), ("PKG-YARD-PREMIUM-WEEKLY", True)):
			plan = frappe.db.get_value("Subscription Plan", {"item": item, "billing_interval": "Month"})
			subscription = frappe._dict(plans=[frappe._dict(plan=plan)])
			self.assertEqual(birthday_month.has_premium(subscription), expected)


class TestLegacyPlans(PropertyCase):
	def make_legacy(self, item: str = LEGACY, visits: int = 4, with_add_on: bool = True) -> str:
		customer, address = make_property(f"Legacy {frappe.generate_hash(length=6)}", "migration@example.com")
		set_drawing(address, 500, 0, 0)
		plan = make_plan(f"Legacy {frappe.generate_hash(length=6)}", item, 812.5, visits_per_month=visits)
		name = make_subscription(customer, plan, service_address=address)
		if with_add_on:
			doc = frappe.get_doc("Subscription", name)
			doc.append(
				"plans", {"plan": make_plan("Test Weed Add On", WEED, 100, visits_per_month=1), "qty": 1}
			)
			doc.save(ignore_permissions=True)
		self.mine.append(name)
		return name

	def choose(self, name: str, item: str) -> None:
		frappe.db.set_value("Subscription", name, MAPPING, item)

	def test_it_waits_until_the_owner_chooses(self):
		name = self.make_legacy()
		before = self.get_state(name)
		row = self.run_tool()[name]
		self.assertEqual(row["result"], "Wait")
		self.assertIn("Move to package", row["note"])
		self.assertEqual(self.get_state(name), before)

	def test_it_moves_at_the_same_price_as_custom_and_keeps_its_add_on(self):
		name = self.make_legacy()
		self.choose(name, YARD)
		before = plan_figures.get_figures(name)
		row = self.run_tool()[name]
		self.assertEqual((row["result"], row["note"]), ("Move", ""))
		after = plan_figures.get_figures(name)
		self.assertEqual(plan_figures.get_differences(before, after, is_same_work=False), [])
		doc = frappe.get_doc("Subscription", name)
		self.assertEqual(len(doc.plans), 2)
		self.assertIsNone(doc.get(MAPPING))
		price = rate_card.get_price(doc, YARD)
		self.assertEqual((price.price_list_rate, price.custom_price_source), (812.5, "Custom"))
		self.assertEqual(self.run_tool(), {})

	def test_an_estate_becomes_a_business_package(self):
		name = self.make_legacy(ESTATE, with_add_on=False)
		self.choose(name, ITEM)
		self.assertEqual(self.run_tool()[name]["result"], "Move")
		self.assertEqual(rate_card.get_sold_item(frappe.get_doc("Subscription", name)), ITEM)

	def test_other_visits_a_month_or_a_wrong_item_wait(self):
		biweekly, wrong = self.make_legacy(visits=2), self.make_legacy()
		self.choose(biweekly, YARD)
		self.choose(wrong, WEED)
		rows = self.run_tool()
		self.assertEqual([rows[name]["result"] for name in (biweekly, wrong)], ["Wait", "Wait"])
		self.assertIn("same visits a month", rows[biweekly]["note"])

	def test_a_price_on_the_customers_own_list_moves(self):
		"""How production's older plans are priced: a price list for each customer."""
		name = self.make_legacy(with_add_on=False)
		plan = frappe.get_doc("Subscription Plan", frappe.get_doc("Subscription", name).plans[0].plan)
		price_list = f"Legacy {frappe.generate_hash(length=6)}"
		values = {"doctype": "Price List", "price_list_name": price_list, "selling": 1, "currency": "ZAR"}
		frappe.get_doc(values).insert()
		price = {"item_code": LEGACY, "price_list": price_list, "price_list_rate": 933.4}
		frappe.get_doc({"doctype": "Item Price", **price}).insert()
		plan.update({"price_determination": "Based On Price List", "price_list": price_list})
		plan.save()
		self.choose(name, YARD)
		self.assertEqual(self.run_tool()[name]["result"], "Move")
		invoice = plan_figures.make_unsaved_invoice(frappe.get_doc("Subscription", name))
		self.assertEqual((invoice.items[0].item_code, invoice.total), (YARD, 933.4))
