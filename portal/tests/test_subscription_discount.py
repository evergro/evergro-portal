"""The discount staff agree on a plan, and the Package Prices report (spec 070 Phase 4)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, flt, getdate, nowdate
from frappe_paystack.utils.late_fee_amendment import amend_with_late_fee

from portal.evergro.report.package_prices import package_prices
from portal.services import offer_subscription, package_price, plan_pause
from portal.tests.package_utils import make_invoice, make_property, setup_sold_items
from portal.tests.test_custom_price import make_staff_user
from portal.tests.test_offer_pricing import use_notes_rates

ITEM = "PKG-YARD-STANDARD-WEEKLY"
PRICE = 2000


class DiscountCase(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		use_notes_rates()
		setup_sold_items()

	def setUp(self):
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")
		self.customer, self.address = make_property(
			f"Discount {frappe.generate_hash(length=6)}", "plan-discount@example.com"
		)

	def make_plan(self, interval: str = "Month", **discount) -> str:
		parts = {"visit_amount": PRICE, "referral_base": PRICE}
		package_price.set_price(ITEM, self.customer, self.address, PRICE, **parts)
		start = offer_subscription.get_start_dates(self.address, 1)[0]
		lines = [{"item_code": ITEM, "qty": 1}]
		name = offer_subscription.make_subscription(
			self.customer, self.address, lines, start, interval=interval
		)["subscription"]
		subscription = frappe.get_doc("Subscription", name)
		subscription.update(discount)
		subscription.save()
		return name


class TestOnTheInvoice(DiscountCase):
	def test_a_percent_and_an_amount_come_off_the_total(self):
		for discount, total in (
			({"custom_discount_percent": 10}, 1800),
			({"custom_discount_amount": 150}, 1850),
			({"custom_discount_percent": 10, "custom_discount_amount": 150}, 1650),
			# Never below nothing
			({"custom_discount_amount": 5000}, 0),
		):
			with self.subTest(discount=discount):
				frappe.db.delete("Subscription", {"custom_service_address": self.address})
				invoice = make_invoice(self.make_plan(**discount))
				self.assertEqual(invoice.grand_total, total)
				self.assertEqual(invoice.items[0].rate, PRICE)

	def test_it_is_added_to_the_referral_discount(self):
		name = self.make_plan(custom_discount_percent=10)
		frappe.db.set_value("Subscription", name, "additional_discount_amount", 200)
		self.assertEqual(make_invoice(name).discount_amount, 400)

	def test_it_is_added_to_a_percent_of_erpnext(self):
		name = self.make_plan(custom_discount_amount=100)
		frappe.db.set_value("Subscription", name, "additional_discount_percentage", 5)
		self.assertEqual(make_invoice(name).grand_total, PRICE - 100 - 100)

	def test_a_year_takes_twelve_months_of_it(self):
		plain = make_invoice(self.make_plan("Year"))
		frappe.db.delete("Subscription", {"custom_service_address": self.address})
		invoice = make_invoice(self.make_plan("Year", custom_discount_percent=10, custom_discount_amount=100))
		self.assertEqual(flt(plain.grand_total - invoice.grand_total, 2), 12 * (200 + 100))

	def test_the_pause_fee_is_not_discounted(self):
		name = self.make_plan(custom_discount_percent=50)
		doc = frappe.get_doc("Subscription", name)
		start = getdate(doc.current_invoice_start)
		frappe.db.set_value(
			"Subscription", name, {"custom_paused_from": start, "custom_paused_until": add_months(start, 1)}
		)
		frappe.db.set_single_value("Evergro Portal Settings", "pause_fee_per_month", 100)
		invoice = make_invoice(name)
		self.assertEqual(invoice.items[0].item_code, plan_pause.PAUSE_FEE_ITEM)
		self.assertEqual((invoice.grand_total, invoice.discount_amount), (100, 0))

	def test_a_late_fee_keeps_the_same_total_plus_the_fee(self):
		invoice = make_invoice(self.make_plan(custom_discount_percent=10))
		if invoice.docstatus == 0:
			invoice.submit()
		with patch("frappe_paystack.utils.late_fee_amendment.last_transaction", return_value=None):
			amended = amend_with_late_fee(invoice, 10)
		self.assertEqual(amended.grand_total, 1800 + 180)


class TestWhoMayChangeIt(DiscountCase):
	def test_only_a_sales_manager(self):
		name = self.make_plan()
		subscription = frappe.get_doc("Subscription", name)
		subscription.custom_discount_percent = 10
		make_staff_user("discount-sales@example.com", "Sales User")
		make_staff_user("discount-manager@example.com", "Sales Manager")
		frappe.set_user("discount-sales@example.com")
		with self.assertRaises(frappe.PermissionError):
			subscription.save(ignore_permissions=True)
		frappe.set_user("discount-manager@example.com")
		frappe.get_doc("Subscription", name).update({"custom_discount_percent": 10}).save(
			ignore_permissions=True
		)
		# Any other save by someone else leaves the discount and is allowed
		frappe.set_user("discount-sales@example.com")
		frappe.get_doc("Subscription", name).save(ignore_permissions=True)

	def test_a_percent_over_a_hundred_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_plan(custom_discount_percent=101)


class TestReport(DiscountCase):
	def get_row(self, **filters) -> dict | None:
		_columns, rows = package_prices.execute(filters)
		return next((row for row in rows if row["customer"] == self.customer), None)

	def test_it_shows_the_price_the_rate_card_and_the_discount(self):
		self.make_plan(custom_discount_percent=10)
		row = self.get_row()
		self.assertEqual((row["price"], row["source"], row["discount"]), (PRICE, "Rate card", "10%"))
		self.assertGreater(row["rate_card"], 0)
		self.assertEqual(row["difference"], flt(PRICE - row["rate_card"], 2))
		self.assertTrue(self.get_row(differs=1))
		self.assertIsNone(self.get_row(source="Custom"))
		self.assertIsNone(self.get_row(review_overdue=1))

	def test_a_hand_price_past_its_review_date_is_found(self):
		self.make_plan()
		row = package_price.get(ITEM, self.customer, self.address, add_days(nowdate(), 10))
		frappe.db.set_value(
			"Item Price",
			row.name,
			{"custom_price_source": "Custom", "custom_review_date": add_days(nowdate(), -1)},
		)
		self.assertTrue(self.get_row(source="Custom", review_overdue=1))

	def test_a_plan_without_a_price_is_listed(self):
		self.make_plan()
		frappe.db.delete("Item Price", {"customer": self.customer})
		self.assertEqual(self.get_row()["source"], "No price")

	def test_a_customer_cannot_read_it(self):
		frappe.set_user("plan-discount@example.com")
		# Frappe skips role checks while flags.in_test is set
		self.addCleanup(setattr, frappe.flags, "in_test", True)
		frappe.flags.in_test = False
		with self.assertRaises(frappe.PermissionError):
			package_prices.execute()
