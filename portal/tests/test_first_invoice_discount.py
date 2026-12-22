"""The offer's reward and deals on the first invoice of a sign-up's subscription only (spec 029 Phase 3)."""

import json

import frappe
from frappe.utils import flt

from portal.services import first_invoice_discount
from portal.tests.test_offer_sign_up import SignUpCase

AGENT = "Administrator"
PACKAGE_ITEM = "PKG-YARD-ESSENTIAL-BIWEEKLY"


class DiscountCase(SignUpCase):
	def setUp(self):
		super().setUp()
		self.campaign = frappe.db.get_value("Campaign", {"custom_slug": self.slug})
		frappe.db.set_single_value("Evergro Portal Settings", "quote_follow_up_agent", AGENT)
		# Each test sets its own reward; the campaign keeps only the GreenCare deal (goal:green)
		frappe.db.delete("Campaign Deal", {"parent": self.campaign, "deal_type": "Free first cut"})

	def set_reward(self, reward: str, value: float = 0):
		frappe.db.set_value(
			"Campaign", self.campaign, {"custom_reward_type": reward, "custom_reward_value": value}
		)

	def make_invoice(self, subscription: str):
		frappe.set_user("Administrator")
		doc = frappe.get_doc("Subscription", subscription)
		invoice = doc.create_invoice(posting_date=doc.current_invoice_start)
		return frappe.get_doc("Sales Invoice", invoice.name)

	def lines(self, invoice) -> dict:
		return {item.item_code: item for item in invoice.items}


class TestFirstInvoiceDiscount(DiscountCase):
	def get_line(self, subscription: str):
		"""The invoice's package line, with what a visit and the GreenCare in it cost."""
		invoice = self.make_invoice(subscription)
		[line] = [item for item in invoice.items if item.item_code.startswith("PKG-YARD-")]
		price = frappe.db.get_value(
			"Item Price", {"customer": invoice.customer, "item_code": line.item_code}, "custom_visit_amount"
		)
		return invoice, line, price

	def test_a_free_first_cut_weekly_takes_a_quarter_off_the_visit_part_of_the_first_invoice_only(self):
		self.set_reward("Free first cut")
		subscription = self.sign_up(selection=self.selection(answers={}))["subscription"]
		invoice, line, visit = self.get_line(subscription)
		self.assertAlmostEqual(line.discount_amount, visit / 4, delta=0.01)
		add_on = next(item for item in invoice.items if item.item_code == "SRV-POOP-SCOOP-ADDON")
		self.assertEqual(flt(add_on.discount_percentage), 0)
		self.assertEqual(flt(self.get_line(subscription)[1].discount_percentage), 0)

	def test_a_free_add_on_deal_on_the_greencare_inside_the_line_is_free_once(self):
		self.set_reward("")
		subscription = self.sign_up()["subscription"]
		_invoice, line, visit = self.get_line(subscription)
		self.assertAlmostEqual(line.amount, visit, delta=0.01)
		second = self.get_line(subscription)[1]
		self.assertGreater(second.amount, visit)

	def test_the_referral_discount_on_the_subscription_still_applies_with_the_line_discount(self):
		self.set_reward("Discount %", 10)
		subscription = self.sign_up(selection=self.selection(answers={}))["subscription"]
		frappe.set_user("Administrator")
		frappe.db.set_value("Subscription", subscription, "additional_discount_percentage", 5)
		invoice, line, visit = self.get_line(subscription)
		self.assertEqual(flt(invoice.additional_discount_percentage), 5)
		self.assertAlmostEqual(line.discount_amount, visit / 10, delta=0.01)
		self.assertAlmostEqual(invoice.net_total, invoice.total * 0.95, delta=0.05)

	def test_a_fixed_price_brings_the_visit_part_to_that_price(self):
		self.set_reward("Fixed price", 500)
		subscription = self.sign_up(selection=self.selection(answers={}, add_ons=[]))["subscription"]
		_invoice, line, visit = self.get_line(subscription)
		# The GreenCare inside the line is charged beside the fixed price
		self.assertAlmostEqual(line.amount - (line.price_list_rate - visit), 500, delta=0.05)


class TestOfferPercents(DiscountCase):
	def get(self, deals, reward=None):
		package = {"id": "PKG-ESSENTIAL", "visitsPerMonth": 2}
		lines = [
			{
				"item_code": PACKAGE_ITEM,
				"qty": 1,
				"rate": 1000,
				"custom_price_parts": json.dumps({"rate": 1000, "visit_amount": 1000, "extra_item": None}),
			},
			{"item_code": "SRV-POOP-SCOOP-ADDON", "qty": 1, "rate": 250},
		]
		self.set_reward(reward or "")
		return first_invoice_discount.get_offer_percents(self.campaign, deals, package, lines)

	def test_a_fortnightly_free_cut_is_half_and_two_discounts_never_pass_a_hundred(self):
		offer = self.get([{"type": "Percent off first month", "value": 50}], "Free first cut")
		self.assertEqual(offer["percents"][PACKAGE_ITEM], 75)
		self.assertEqual(offer["percents"]["SRV-POOP-SCOOP-ADDON"], 50)

	def test_a_deal_for_another_package_does_nothing(self):
		offer = self.get([{"type": "Free first cut", "package": "PKG-PREMIUM"}])
		self.assertEqual(offer["percents"], {})

	def test_a_free_cut_from_the_reward_and_a_deal_is_one_free_cut(self):
		offer = self.get([{"type": "Free first cut"}], "Free first cut")
		self.assertEqual(offer["percents"][PACKAGE_ITEM], 50)

	def test_a_coupon_deal_makes_one_todo(self):
		offer = self.get([{"type": "Coupon Code", "couponCode": "SPRING10", "label": "10% off"}])
		self.assertEqual(offer["percents"], {})
		frappe.set_user("Administrator")
		subscription = frappe.get_all("Subscription", pluck="name", limit=1)[0]
		before = frappe.db.count(
			"ToDo", {"reference_name": subscription, "description": ["like", "%SPRING10%"]}
		)
		first_invoice_discount.set_offer_discounts(subscription, offer)
		after = frappe.db.count(
			"ToDo", {"reference_name": subscription, "description": ["like", "%SPRING10%"]}
		)
		self.assertEqual(after - before, 1)
