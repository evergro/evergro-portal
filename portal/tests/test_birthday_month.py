"""Premium's birthday month: half off the visit lines of the birthday-month invoice (spec 033 Phase 3)."""

import frappe
from frappe.utils import add_days, add_months, flt, get_first_day, getdate, nowdate

from portal.api import portal as portal_api
from portal.services import birthday_month, first_invoice_discount, sign_up_lock
from portal.tests.test_offer_sign_up import EMAIL, SignUpCase


class TestBirthdayMonth(SignUpCase):
	def setUp(self):
		super().setUp()
		# The invoice whose period starts on the first of next month is the birthday-month invoice
		self.period_start = get_first_day(add_months(nowdate(), 1))

	def tearDown(self):
		frappe.set_user("Administrator")

	def make_plan(self, package="PKG-PREMIUM", months=7, birthday=True):
		frappe.set_user("Guest")
		subscription = self.sign_up(selection=self.selection(answers={}, package=package, add_ons=[]))[
			"subscription"
		]
		frappe.set_user("Administrator")
		# An existing customer has paid (spec 064)
		customer = frappe.db.get_value("Subscription", subscription, "party")
		frappe.db.set_value("Customer", customer, sign_up_lock.FLAG, 0)
		frappe.db.set_value(
			"Subscription Plan Detail", {"parent": subscription}, first_invoice_discount.FIELD, 0
		)
		frappe.db.set_value(
			"Subscription", subscription, "start_date", add_months(self.period_start, -months)
		)
		frappe.db.set_value(
			"User", EMAIL, "birth_date", f"1990-{self.period_start.month:02d}-12" if birthday else None
		)
		return subscription

	def make_invoice(self, subscription, start=None):
		frappe.set_user("Administrator")
		doc = frappe.get_doc("Subscription", subscription)
		start = start or self.period_start
		invoice = doc.create_invoice(
			from_date=start, to_date=add_days(add_months(start, 1), -1), posting_date=start
		)
		return {item.item_code: item for item in frappe.get_doc("Sales Invoice", invoice.name).items}

	def assert_half_off(self, lines):
		"""Half off the visit part of the one line: the GreenCare inside it is not discounted."""
		[line] = lines.values()
		self.assertAlmostEqual(line.discount_amount, self.get_visit_amount(line) / 2, delta=0.01)

	def get_visit_amount(self, line) -> float:
		customer = frappe.db.get_value("Sales Invoice", line.parent, "customer")
		return frappe.db.get_value(
			"Item Price", {"customer": customer, "item_code": line.item_code}, "custom_visit_amount"
		)

	def assert_full_price(self, lines):
		[line] = lines.values()
		self.assertEqual(flt(line.discount_percentage), 0)

	def test_seven_months_of_premium_with_no_late_invoice_halves_the_visit_lines_of_that_invoice_only(self):
		subscription = self.make_plan()
		self.assert_half_off(self.make_invoice(subscription))
		self.assert_full_price(self.make_invoice(subscription, add_months(self.period_start, 1)))

	def test_five_months_gets_nothing(self):
		self.assert_full_price(self.make_invoice(self.make_plan(months=5)))

	def test_an_invoice_overdue_past_the_pause_days_in_the_window_gets_nothing(self):
		subscription = self.make_plan()
		late = frappe.get_doc(
			"Sales Invoice",
			frappe.get_doc("Subscription", subscription)
			.create_invoice(posting_date=add_days(nowdate(), -40))
			.name,
		)
		if late.docstatus == 0:
			late.submit()
		# 14 days by frappe_paystack's default; the site's Paystack Gateway Setting wins (20 days on the spec's example)
		overdue = birthday_month.get_late_days() + 6
		frappe.db.set_value("Sales Invoice", late.name, "due_date", add_days(nowdate(), -overdue))
		self.assert_full_price(self.make_invoice(subscription))

	def test_standard_gets_nothing(self):
		self.assert_full_price(self.make_invoice(self.make_plan(package="PKG-STANDARD")))

	def test_no_birthday_gets_nothing(self):
		self.assert_full_price(self.make_invoice(self.make_plan(birthday=False)))

	def test_a_referral_discount_and_the_birthday_both_apply(self):
		subscription = self.make_plan()
		frappe.db.set_value("Subscription", subscription, "additional_discount_percentage", 10)
		lines = self.make_invoice(subscription)
		self.assert_half_off(lines)
		invoice = frappe.get_doc("Sales Invoice", next(iter(lines.values())).parent)
		self.assertEqual(flt(invoice.additional_discount_percentage), 10)

	def test_a_first_invoice_discount_and_the_birthday_combine(self):
		subscription = self.make_plan()
		row = frappe.get_doc("Subscription", subscription).plans[0]
		frappe.db.set_value("Subscription Plan Detail", row.name, first_invoice_discount.FIELD, 50)
		item = frappe.db.get_value("Subscription Plan", row.plan, "item")
		line = self.make_invoice(subscription)[item]
		# Half off, then half off again, of the visit part
		self.assertAlmostEqual(line.discount_amount, self.get_visit_amount(line) * 0.75, delta=0.01)

	def test_home_shows_the_card_only_in_the_month_before(self):
		subscription = self.make_plan()
		frappe.db.set_value("Subscription", subscription, "current_invoice_start", getdate(nowdate()))
		customer = frappe.db.get_value("Subscription", subscription, "party")
		card = birthday_month.get_birthday_month(customer)
		self.assertEqual(card, {"month": self.period_start.strftime("%B"), "percent": 50})
		frappe.db.set_value(
			"User", EMAIL, "birth_date", f"1990-{add_months(self.period_start, 1).month:02d}-12"
		)
		self.assertIsNone(birthday_month.get_birthday_month(customer))
		frappe.set_user(EMAIL)
		self.assertIn("birthdayMonth", portal_api.get_home())
