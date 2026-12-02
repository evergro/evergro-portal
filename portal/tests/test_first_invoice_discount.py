"""The offer's reward and deals on the first invoice of a sign-up's subscription only (spec 029 Phase 3)."""

import frappe
from frappe.utils import flt

from portal.services import first_invoice_discount, offer_catalogue
from portal.tests.test_offer_sign_up import SignUpCase

AGENT = "Administrator"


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
	def test_a_free_first_cut_weekly_takes_a_quarter_off_the_visit_lines_of_the_first_invoice_only(self):
		self.set_reward("Free first cut")
		subscription = self.sign_up(selection=self.selection(answers={}))["subscription"]
		first = self.lines(self.make_invoice(subscription))
		self.assertEqual(flt(first["SVC-LAWN-SM"].discount_percentage), 25)
		self.assertAlmostEqual(first["SVC-LAWN-SM"].rate, first["SVC-LAWN-SM"].price_list_rate * 0.75)
		self.assertEqual(flt(first["SRV-POOP-SCOOP-ADDON"].discount_percentage), 0)
		greencare = next(code for code in first if code in offer_catalogue.GREENCARE)
		self.assertEqual(flt(first[greencare].discount_percentage), 0)
		second = self.lines(self.make_invoice(subscription))
		self.assertEqual(flt(second["SVC-LAWN-SM"].discount_percentage), 0)

	def test_a_free_add_on_deal_is_free_once(self):
		self.set_reward("")
		subscription = self.sign_up()["subscription"]
		first = self.make_invoice(subscription)
		greencare = next(item for item in first.items if item.item_code in offer_catalogue.GREENCARE)
		self.assertEqual((flt(greencare.discount_percentage), greencare.amount), (100, 0))
		second = self.make_invoice(subscription)
		greencare = next(item for item in second.items if item.item_code in offer_catalogue.GREENCARE)
		self.assertGreater(greencare.amount, 0)

	def test_the_referral_discount_on_the_subscription_still_applies_with_the_line_discount(self):
		self.set_reward("Discount %", 10)
		subscription = self.sign_up(selection=self.selection(answers={}))["subscription"]
		frappe.set_user("Administrator")
		frappe.db.set_value("Subscription", subscription, "additional_discount_percentage", 5)
		invoice = self.make_invoice(subscription)
		self.assertEqual(flt(invoice.additional_discount_percentage), 5)
		self.assertEqual(flt(self.lines(invoice)["SVC-LAWN-SM"].discount_percentage), 10)
		self.assertAlmostEqual(invoice.net_total, invoice.total * 0.95, delta=0.05)

	def test_a_fixed_price_brings_the_visit_lines_to_that_price(self):
		self.set_reward("Fixed price", 500)
		subscription = self.sign_up(selection=self.selection(answers={}, add_ons=[]))["subscription"]
		invoice = self.make_invoice(subscription)
		visit = sum(item.amount for item in invoice.items if item.item_code not in offer_catalogue.GREENCARE)
		# A line's rate has two decimals, so a per m² line lands within a few rand of the price (decisions #76)
		self.assertAlmostEqual(visit, 500, delta=10)


class TestOfferPercents(DiscountCase):
	def get(self, deals, reward=None):
		package = {"id": "PKG-ESSENTIAL", "visitsPerMonth": 2, "lines": [{"item": "SVC-LAWN-SM"}]}
		lines = [
			{"item_code": "PKG-ESSENTIAL", "qty": 2, "rate": 0},
			{"item_code": "SVC-LAWN-SM", "qty": 400, "rate": 0.8},
			{"item_code": "SRV-POOP-SCOOP-ADDON", "qty": 1, "rate": 250},
		]
		self.set_reward(reward or "")
		return first_invoice_discount.get_offer_percents(self.campaign, deals, package, lines)

	def test_a_fortnightly_free_cut_is_half_and_two_discounts_never_pass_a_hundred(self):
		offer = self.get([{"type": "Percent off first month", "value": 50}], "Free first cut")
		self.assertEqual(offer["percents"]["SVC-LAWN-SM"], 75)
		self.assertEqual(offer["percents"]["SRV-POOP-SCOOP-ADDON"], 50)

	def test_a_deal_for_another_package_does_nothing(self):
		offer = self.get([{"type": "Free first cut", "package": "PKG-PREMIUM"}])
		self.assertEqual(offer["percents"], {})

	def test_a_free_cut_from_the_reward_and_a_deal_is_one_free_cut(self):
		offer = self.get([{"type": "Free first cut"}], "Free first cut")
		self.assertEqual(offer["percents"]["SVC-LAWN-SM"], 50)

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
