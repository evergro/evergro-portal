"""A quote with plan options: the page's choices, the total, and accepting one plan (spec 061 Phase 5)."""

from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import staff
from portal.services import (
	offer_pricing,
	property_quotation,
	quote_accept,
	quote_choices,
	quote_link,
	quote_print,
)
from portal.tests.test_offer_subscription import make_priced_property, make_submitted_quote
from portal.tests.test_property_quotation import make_staff

STANDARD_WEEKLY = "plan:PKG-STANDARD:Weekly"
PREMIUM_BIWEEKLY = "plan:PKG-PREMIUM:Fortnightly"
INVITE = "portal.services.quote_accept.invite_to_portal"


def get_option_amount(quotation, option: str) -> float:
	return round(sum(row.amount for row in quotation.items if row.custom_choice_group == option), 2)


class QuoteChoiceCase(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.customer, self.address = make_priced_property(
			"quote-choices@example.com", f"41 Choice Street {frappe.generate_hash(length=6)}"
		)
		self.name = make_submitted_quote(self.address, "PKG-STANDARD")
		self.quotation = frappe.get_doc("Quotation", self.name)

	def tearDown(self):
		frappe.set_user("Administrator")

	def accept(self, choices=None):
		version = quote_link.offers.get_terms_version(self.quotation.terms)
		key = quote_link.get_share_key(self.quotation)
		frappe.set_user("Guest")
		try:
			with patch(INVITE, return_value="Invited"):
				return quote_accept.accept(self.name, key, "Sipho Dlamini", [], version, "deposit", choices)
		finally:
			frappe.set_user("Administrator")


class TestOptionsOnTheQuote(QuoteChoiceCase):
	def test_every_priced_package_is_an_option_at_both_frequencies_and_standard_is_recommended(self):
		options = quote_choices.get_groups(self.quotation)["plan"]
		self.assertEqual(len(options), 6)
		self.assertEqual(quote_choices.get_recommended(self.quotation), [STANDARD_WEEKLY])

	def test_each_option_costs_what_the_offer_page_charges_for_the_same_area_and_frequency(self):
		areas = property_quotation.get_areas(frappe.get_doc("Address", self.address))
		for frequency in ("Weekly", "Fortnightly"):
			for package in offer_pricing.get_packages(areas, frequency):
				option = quote_choices.make_option_id(package["id"], frequency)
				self.assertAlmostEqual(
					get_option_amount(self.quotation, option), package["perMonth"], places=2
				)

	def test_a_staff_quote_has_the_lines_an_offer_sign_up_makes_for_the_chosen_plan(self):
		address = frappe.get_doc("Address", self.address)
		expected = [
			(line["item_code"], line["qty"], line["rate"])
			for line in property_quotation.get_drawing_lines(address, "PKG-PREMIUM", "Fortnightly", [])
		]
		rows = [row for row in self.quotation.items if row.custom_choice_group == PREMIUM_BIWEEKLY]
		self.assertEqual([(row.item_code, row.qty, row.rate) for row in rows], expected)

	def test_only_the_recommended_plan_counts_in_the_total(self):
		self.assertAlmostEqual(self.quotation.net_total, get_option_amount(self.quotation, STANDARD_WEEKLY))

	def test_the_total_in_words_follows_the_counted_total(self):
		from frappe.utils import money_in_words

		self.assertEqual(
			self.quotation.in_words,
			money_in_words(self.quotation.rounded_total or self.quotation.grand_total, "ZAR"),
		)

	def test_the_page_shows_the_options_and_a_total_for_the_recommended_one(self):
		data = quote_link.serialize_quote(self.quotation)
		self.assertEqual(len(data["choices"]), 6)
		recommended = [choice for choice in data["choices"] if choice["isRecommended"]]
		self.assertEqual([choice["id"] for choice in recommended], [STANDARD_WEEKLY])
		self.assertEqual(data["total"], recommended[0]["perMonth"])
		self.assertTrue(all(line["choice"] for line in data["lines"] if line["choice"]))

	def test_every_line_of_a_plan_option_is_billed_monthly_so_the_summary_has_no_once_off_amount(self):
		data = quote_link.serialize_quote(self.quotation)
		self.assertEqual(data["kind"], "plan")
		option = [line for line in data["lines"] if line["choice"] == STANDARD_WEEKLY]
		self.assertTrue(option)
		self.assertEqual({line["frequency"] for line in option}, {"monthly"})
		monthly = sum(line["amount"] for line in option)
		pill = next(choice for choice in data["choices"] if choice["id"] == STANDARD_WEEKLY)
		self.assertAlmostEqual(monthly, pill["perMonth"], places=2)

	def test_staff_can_make_another_plan_the_recommended_one(self):
		frappe.set_user(make_staff())
		name = staff.make_quotation(self.address, "PKG-ESSENTIAL", "Fortnightly")
		quotation = frappe.get_doc("Quotation", name)
		self.assertEqual(quote_choices.get_recommended(quotation), ["plan:PKG-ESSENTIAL:Fortnightly"])


class TestAcceptingAChoice(QuoteChoiceCase):
	def get_subscription_visits(self) -> set:
		subscription = frappe.get_doc(
			"Subscription", frappe.db.get_value("Quotation", self.name, "custom_subscription")
		)
		plans = [
			frappe.db.get_value("Subscription Plan", row.plan, ["item", "custom_visits_per_month"])
			for row in subscription.plans
		]
		return {visits for item, visits in plans if item == "SVC-LAWN-SM"}

	def get_subscription_items(self) -> set:
		subscription = frappe.get_doc(
			"Subscription", frappe.db.get_value("Quotation", self.name, "custom_subscription")
		)
		return {frappe.db.get_value("Subscription Plan", row.plan, "item") for row in subscription.plans}

	def test_accepting_premium_biweekly_on_a_quote_made_for_standard_weekly_starts_that_plan(self):
		result = self.accept([PREMIUM_BIWEEKLY])
		self.assertEqual(result["next"], "invite")
		self.assertEqual(self.get_subscription_visits(), {2})
		areas = property_quotation.get_areas(frappe.get_doc("Address", self.address))
		premium = next(
			row for row in offer_pricing.get_packages(areas, "Fortnightly") if row["id"] == "PKG-PREMIUM"
		)
		self.assertIn(premium["monthlyExtraItem"], self.get_subscription_items())

	def test_one_option_survives_and_the_quote_total_follows_it(self):
		self.accept([PREMIUM_BIWEEKLY])
		quotation = frappe.get_doc("Quotation", self.name)
		self.assertEqual({row.custom_choice_group for row in quotation.items}, {PREMIUM_BIWEEKLY})
		self.assertAlmostEqual(quotation.net_total, get_option_amount(quotation, PREMIUM_BIWEEKLY))
		data = quote_link.serialize_quote(quotation)
		self.assertEqual(data["status"], "accepted")
		self.assertEqual(data["choices"], [])

	def test_nothing_chosen_takes_the_recommended_plan(self):
		self.accept(None)
		self.assertEqual(self.get_subscription_visits(), {4})
		self.assertEqual(
			{row.custom_choice_group for row in frappe.get_doc("Quotation", self.name).items},
			{STANDARD_WEEKLY},
		)

	def test_a_made_up_option_is_refused_and_nothing_starts(self):
		for choices in (
			["plan:PKG-PREMIUM:Monthly"],
			["plan:PKG-GOLD:Weekly"],
			[123],
			"plan:PKG-PREMIUM:Weekly",
		):
			with self.assertRaises(quote_choices.InvalidChoice):
				self.accept(choices)
		self.assertFalse(frappe.db.get_value("Quotation", self.name, "custom_subscription"))

	def test_two_options_of_one_group_are_refused(self):
		with self.assertRaises(quote_choices.InvalidChoice):
			self.accept([STANDARD_WEEKLY, PREMIUM_BIWEEKLY])
		self.assertEqual(
			len(quote_link.serialize_quote(frappe.get_doc("Quotation", self.name))["choices"]), 6
		)

	def test_a_quote_without_options_refuses_a_choice(self):
		quotation = frappe.get_doc("Quotation", self.name)
		with self.assertRaises(quote_choices.InvalidChoice):
			quote_choices.get_chosen(
				SimpleNamespace(items=[row for row in quotation.items if not row.custom_choice_group]),
				[STANDARD_WEEKLY],
			)


class TestQuotePrint(QuoteChoiceCase):
	"""The quote PDF counts what the page counts (spec 061)."""

	def test_the_print_total_is_the_page_total(self):
		page = quote_link.serialize_quote(self.quotation)
		data = quote_print.get_quote_print_data(self.quotation)
		self.assertEqual(
			data["total"], frappe.utils.fmt_money(page["total"], currency=self.quotation.currency)
		)

	def test_the_other_plans_are_listed_apart_and_not_in_the_lines(self):
		data = quote_print.get_quote_print_data(self.quotation)
		self.assertEqual(len(data["otherOptions"]), 5)
		self.assertIn("Premium, Fortnightly", [option["label"] for option in data["otherOptions"]])
		recommended_rows = [row for row in self.quotation.items if quote_choices.is_counted(row)]
		self.assertEqual(len(data["lines"]), len(recommended_rows))

	def test_an_optional_extra_is_listed_apart_and_left_out_of_the_total(self):
		rows = [row for row in self.quotation.items if quote_choices.is_counted(row)]
		before = quote_print.get_quote_print_data(self.quotation)["total"]
		rows[-1].custom_is_optional = 1
		data = quote_print.get_quote_print_data(self.quotation)
		self.assertEqual(len(data["extras"]), 1)
		self.assertNotEqual(data["total"], before)

	def test_the_printed_quote_says_other_options_and_shows_the_total(self):
		html = frappe.get_print("Quotation", self.name, print_format=quote_print.PRINT_FORMAT)
		data = quote_print.get_quote_print_data(self.quotation)
		self.assertIn("Other options", html)
		self.assertIn(data["total"], html)

	def test_a_quote_without_options_has_no_other_options_heading(self):
		frappe.db.delete("Quotation Item", {"parent": self.name, "custom_choice_group": ["is", "set"]})
		html = frappe.get_print("Quotation", self.name, print_format=quote_print.PRINT_FORMAT)
		self.assertNotIn("Other options", html)

	def test_the_pdf_link_and_the_emails_use_this_format(self):
		self.assertIn("format=Quotation+Plan", quote_link.get_pdf_url(self.quotation))
		self.assertEqual(frappe.db.get_value("Notification", "Quote Sent", "print_format"), "Quotation Plan")
		self.assertEqual(
			frappe.db.get_value("Property Setter", "Quotation-main-default_print_format", "value"),
			"Quotation Plan",
		)
