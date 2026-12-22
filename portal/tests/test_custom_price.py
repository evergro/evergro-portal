"""A price set by hand: the quick quote, its floor, and the changes it locks out (spec 070 Phase 3)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, getdate, nowdate

from portal.api import staff
from portal.services import (
	custom_price,
	offer_subscription,
	package_price,
	plan_access,
	plan_change,
	plan_upgrade,
	property_plan,
	quote_link,
)
from portal.tests.package_utils import make_invoice, make_property, setup_sold_items
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_one_line_quote import STANDARD_WEEKLY, accept, get_option_rows
from portal.tests.test_property_quotation import set_drawing
from portal.tests.utils import make_user

SETTINGS = "Evergro Portal Settings"
ITEM = "PKG-YARD-STANDARD-WEEKLY"
SALES_USER = "custom-price-sales@example.com"
MANAGER = "custom-price-manager@example.com"
REASON = "Agreed on the phone"


def make_staff_user(email: str, role: str) -> str:
	if not frappe.db.exists("User", email):
		make_user(email, role)
		frappe.db.set_value("User", email, "user_type", "System User")
	frappe.get_doc("User", email).add_roles("Sales User", role)
	return email


class CustomPriceCase(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		use_notes_rates()
		setup_sold_items()

	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value(SETTINGS, {"quote_approval_limit": 0, "weekly_minimum_per_visit": 250})
		self.user = make_staff_user(SALES_USER, "Sales User")
		self.manager = make_staff_user(MANAGER, "Sales Manager")
		self.customer, self.address = make_property(
			f"Hand {frappe.generate_hash(length=6)}", "custom-price@example.com"
		)
		# No drawing is needed for a price typed by hand
		set_drawing(self.address, 0, verified=0)

	def tearDown(self):
		frappe.set_user("Administrator")

	def quick_quote(self, price: float = 1800, reason: str = REASON, user: str = SALES_USER):
		frappe.set_user(user)
		try:
			options = [{"package": "PKG-STANDARD", "frequency": "Weekly", "price": price}]
			name = staff.make_quick_quote(self.address, options, reason)
		finally:
			frappe.set_user("Administrator")
		return frappe.get_doc("Quotation", name)

	def submit(self, quotation, user: str = "Administrator"):
		quotation.valid_till = add_months(nowdate(), 1)
		frappe.set_user(user)
		try:
			quotation.submit()
		finally:
			frappe.set_user("Administrator")

	def take(self) -> str:
		quotation = self.quick_quote()
		self.submit(quotation)
		accept(quotation.name, [STANDARD_WEEKLY])
		return frappe.db.get_value("Quotation", quotation.name, "custom_subscription")


class TestQuickQuote(CustomPriceCase):
	def test_accepting_writes_a_custom_price_with_its_reason_and_review_date(self):
		name = self.take()
		price = frappe.get_doc("Item Price", package_price.get(ITEM, self.customer, self.address).name)
		self.assertEqual(
			(
				price.price_list_rate,
				price.custom_price_source,
				price.custom_reason,
				price.custom_visit_amount,
			),
			(1800, "Custom", REASON, 1800),
		)
		self.assertEqual(getdate(price.custom_review_date), getdate(add_months(nowdate(), 12)))
		self.assertEqual(make_invoice(name).items[0].rate, 1800)

	def test_the_customer_never_sees_the_reason(self):
		quotation = self.quick_quote(reason="Secret neighbour discount")
		self.submit(quotation)
		self.assertNotIn("Secret neighbour", str(quote_link.serialize_quote(quotation)))

	def test_below_the_floor_only_a_sales_manager_may_submit(self):
		quotation = self.quick_quote(price=900)
		with self.assertRaises(frappe.PermissionError):
			self.submit(quotation, self.user)
		quotation = frappe.get_doc("Quotation", quotation.name)
		self.submit(quotation, self.manager)
		self.assertEqual(quotation.docstatus, 1)

	def test_a_reason_and_a_price_are_needed(self):
		for price, reason in ((1800, " "), (0, REASON)):
			with self.assertRaises(frappe.ValidationError):
				self.quick_quote(price, reason)

	def test_a_customer_cannot_make_one(self):
		frappe.set_user("custom-price@example.com")
		with self.assertRaises(frappe.PermissionError):
			staff.make_quick_quote(self.address, [], REASON)

	def test_a_rate_card_change_leaves_the_price_alone(self):
		name = self.take()
		frappe.db.set_value(
			"Item Price", {"item_code": "SVC-LAWN-SM", "customer": ["is", "not set"]}, "price_list_rate", 9
		)
		self.assertEqual(make_invoice(name).items[0].rate, 1800)


class TestLocked(CustomPriceCase):
	def test_upgrades_are_refused(self):
		name = self.take()
		subscription = frappe.get_doc("Subscription", name)
		self.assertEqual(plan_upgrade.get_problem(subscription), custom_price.get_agreed_message())
		with self.assertRaises(plan_change.ChangeNotAllowed):
			plan_change.change(name, self.customer, "PKG-PREMIUM", "Weekly")

	def test_your_price_is_refused_after_the_plan_ended(self):
		name = self.take()
		frappe.db.set_value("Subscription", name, "status", "Cancelled")
		start = offer_subscription.get_start_dates(self.address)[0]
		with (
			patch.object(property_plan, "has_card", return_value=True),
			self.assertRaisesRegex(frappe.ValidationError, "agreed with us"),
		):
			property_plan.start_plan(self.address, self.customer, "PKG-STANDARD", "Weekly", [], start)


class TestOnTheSubscription(CustomPriceCase):
	def make_running(self) -> str:
		name = self.take()
		invoice = make_invoice(name)
		# As billing does: the period rolls on, so the next one is not yet invoiced
		start = add_days(invoice.to_date, 1)
		frappe.db.set_value(
			"Subscription",
			name,
			{"current_invoice_start": start, "current_invoice_end": add_days(add_months(start, 1), -1)},
		)
		set_drawing(self.address, 700, 150, 80)
		return name

	def get_prices(self, name: str) -> tuple[float, float, str]:
		"""(today's price, the next period's price, the next period start)."""
		day = plan_access.get_next_period_start(frappe.get_doc("Subscription", name))
		today = package_price.get(ITEM, self.customer, self.address)
		then = package_price.get(ITEM, self.customer, self.address, day)
		return today.price_list_rate, then.price_list_rate, day

	def test_set_by_hand_and_return_to_rate_card_start_with_the_next_period(self):
		name = self.make_running()
		staff.set_price_by_hand(name, 1900, "Bigger garden shed")
		now, later, day = self.get_prices(name)
		self.assertEqual((now, later), (1800, 1900))
		staff.return_to_rate_card(name)
		now, later, _day = self.get_prices(name)
		row = package_price.get(ITEM, self.customer, self.address, day)
		self.assertEqual((now, row.custom_price_source), (1800, "Rate card"))
		self.assertNotEqual(later, 1900)

	def test_a_price_typed_in_desk_becomes_custom_and_keeps_its_parts_in_step(self):
		name = self.make_running()
		row = package_price.get(ITEM, self.customer, self.address)
		price = frappe.get_doc("Item Price", row.name)
		price.price_list_rate = 2000
		price.save()
		self.assertEqual(
			(price.custom_price_source, price.custom_visit_amount, price.custom_referral_base),
			("Custom", 2000, 2000),
		)
		self.assertTrue(price.custom_reason)
		self.assertTrue(name)
