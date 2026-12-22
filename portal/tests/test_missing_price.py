"""A sold Item with no price stops its invoice and nothing else (spec 070 Decision 11), and ERPNext writes no price from
a quote or invoice."""

import json
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate

from portal.services import (
	home,
	notification_events,
	package_price,
	plan_access,
	properties,
	referrals,
	visit_schedule,
)
from portal.tests.package_utils import make_invoice, make_line_plan, make_property, setup_sold_items
from portal.tests.test_offer_pricing import use_notes_rates

ITEM = "PKG-YARD-ESSENTIAL-WEEKLY"
PRICE_FILTER = {"item_code": ITEM}


class TestMissingPrice(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		use_notes_rates()
		setup_sold_items()

	def setUp(self):
		frappe.set_user("Administrator")
		self.customer, self.address = make_property("Missing price")
		self.name = make_line_plan(self.customer, self.address, "PKG-ESSENTIAL", "Weekly")
		frappe.db.delete("Item Price", {**PRICE_FILTER, "customer": self.customer})
		frappe.db.delete("Service Visit", {"subscription": self.name})

	def test_the_invoice_fails(self):
		with self.assertRaises(package_price.PackagePriceMissing):
			make_invoice(self.name)

	def test_home_the_plan_and_the_property_still_load_with_no_amount(self):
		plans = plan_access.get_plans(self.customer)
		self.assertEqual([(card["id"], card["perMonth"]) for card in plans], [(self.name, None)])
		self.assertTrue(home.get_home(self.customer))
		self.assertEqual(len(properties.get_property(self.address, self.customer)["plans"]), 1)

	def test_the_visit_is_still_made_without_a_budget(self):
		visit_schedule.create_visits()
		visits = frappe.get_all(
			"Service Visit",
			filters={"subscription": self.name},
			fields=["visit_revenue", "budgeted_hours"],
			order_by="scheduled_date asc",
		)
		self.assertTrue(visits)
		self.assertEqual(
			{(visit.visit_revenue or 0, visit.budgeted_hours or 0) for visit in visits}, {(0, 0)}
		)

	def test_the_referral_job_logs_the_plan_and_carries_on(self):
		customer, address = make_property("Priced friend", "priced-friend@example.com")
		other = make_line_plan(customer, address, "PKG-ESSENTIAL", "Weekly")
		with (
			patch.object(referrals, "get_discount_percent", return_value=10),
			patch.object(package_price, "log_missing") as log,
		):
			referrals.sync_discount(self.customer)
			referrals.sync_discount(customer)
		log.assert_called_once()
		self.assertEqual(log.call_args.args[0], self.name)
		self.assertGreater(frappe.db.get_value("Subscription", other, "additional_discount_amount"), 0)

	def test_the_plan_changed_message_is_left_out(self):
		subscription = frappe.get_doc("Subscription", self.name)
		subscription.flags.is_plan_change_told = False
		before = frappe.get_doc("Subscription", self.name)
		before.plans[0].qty = 2
		subscription._doc_before_save = before
		with patch.object(notification_events, "notify") as notify:
			notification_events.send_plan_changed(subscription)
		notify.assert_not_called()


class TestErpnextPriceWriting(FrappeTestCase):
	"""With both Stock Settings switches on, which production may have."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		use_notes_rates()
		setup_sold_items()

	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value(
			"Stock Settings",
			{"auto_insert_price_list_rate_if_missing": 1, "update_existing_price_list_rate": 1},
		)
		frappe.clear_document_cache("Stock Settings", "Stock Settings")
		self.addCleanup(frappe.clear_document_cache, "Stock Settings", "Stock Settings")

	def get_prices(self) -> list:
		return frappe.get_all(
			"Item Price",
			filters={"item_code": ["like", "PKG-YARD-%"]},
			fields=["name", "customer", "price_list_rate"],
			order_by="name asc",
		)

	def submit_quote(self, customer: str, rate: float):
		quotation = frappe.get_doc(
			{
				"doctype": "Quotation",
				"quotation_to": "Customer",
				"party_name": customer,
				"transaction_date": nowdate(),
				"selling_price_list": "Standard Selling",
				"items": [
					{
						"item_code": ITEM,
						"qty": 1,
						"rate": rate,
						"price_list_rate": rate,
						"custom_price_parts": json.dumps({"rate": rate}),
					}
				],
			}
		)
		quotation.insert()
		quotation.submit()

	def test_a_quote_makes_no_general_price_and_changes_no_customers_price(self):
		customer, address = make_property("Guard quote")
		before = self.get_prices()
		self.submit_quote(customer, 999)
		self.assertEqual(self.get_prices(), before)
		package_price.set_price(ITEM, customer, address, 1500, visit_amount=1500, referral_base=1000)
		before = self.get_prices()
		self.submit_quote(customer, 999)
		self.assertEqual(self.get_prices(), before)

	def test_an_invoice_changes_no_customers_price(self):
		customer, address = make_property("Guard invoice")
		plan = make_line_plan(customer, address, "PKG-ESSENTIAL", "Weekly")
		before = self.get_prices()
		invoice = make_invoice(plan)
		if invoice.docstatus == 0:
			invoice.submit()
		self.assertEqual(self.get_prices(), before)

	def test_every_request_and_job_is_guarded(self):
		for hook in ("before_request", "before_job"):
			self.assertIn("portal.services.price_guard.apply", frappe.get_hooks(hook))
