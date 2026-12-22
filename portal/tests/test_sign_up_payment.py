"""How a new customer pays at sign-up: the card check, the month now or a year now at the annual discount (spec 043)."""

from unittest.mock import patch

import frappe
from frappe.utils import add_days, add_months, flt, get_last_day, getdate

from portal.services import (
	billing_day,
	offer_sign_up,
	offer_subscription,
	referrals,
	sign_up_payment,
	visit_budget,
)
from portal.tests.test_offer_sign_up import SignUpCase
from portal.tests.utils import get_type_keys

SETTINGS = "Evergro Portal Settings"


def make_fiscal_year(day) -> None:
	"""The test site's fiscal years stop in February 2027; a yearly renewal is posted a year ahead."""
	from erpnext.accounts.utils import FiscalYearError, get_fiscal_year

	company = frappe.defaults.get_global_default("company")
	try:
		get_fiscal_year(day, company=company)
	except FiscalYearError:
		frappe.get_doc(
			{
				"doctype": "Fiscal Year",
				"year": f"Spec 043 {day}",
				"year_start_date": day,
				"year_end_date": day,
				"is_short_year": 1,
				"companies": [{"company": company}],
			}
		).insert(ignore_permissions=True)


class PaymentCase(SignUpCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		offer_subscription.seed_yearly_plans()
		frappe.db.set_single_value(SETTINGS, {"annual_discount_percent": 10, "card_check_amount": 1})
		frappe.set_user("Guest")

	def choices(self, **changes) -> dict:
		answer = offer_sign_up.get_payment_choices(self.slug, self.selection(**changes))
		return {**answer, "byId": {row["id"]: row for row in answer["choices"]}}

	def sign_up_paying(self, payment: str) -> dict:
		result = self.sign_up(selection=self.selection(payment=payment))
		frappe.set_user("Administrator")
		return result

	def get_invoices(self, subscription: str) -> list:
		return frappe.get_all(
			"Sales Invoice",
			filters={"subscription": subscription, "docstatus": 1},
			fields=["name", "posting_date", "due_date", "outstanding_amount", "from_date", "to_date"],
			order_by="from_date asc",
		)


class TestChoices(PaymentCase):
	def test_the_answer_is_the_type_and_yearly_plans_are_seeded_once(self):
		answer = offer_sign_up.get_payment_choices(self.slug, self.selection())
		self.assertEqual(sorted(answer), sorted(get_type_keys("PaymentChoices")))
		self.assertEqual(sorted(answer["choices"][0]), sorted(get_type_keys("PaymentChoice")))
		frappe.set_user("Administrator")
		count = frappe.db.count("Subscription Plan", {"billing_interval": "Year"})
		offer_subscription.seed_yearly_plans()
		self.assertEqual(frappe.db.count("Subscription Plan", {"billing_interval": "Year"}), count)

	def test_three_choices_with_the_card_check_first(self):
		answer = self.choices()
		self.assertEqual([row["id"] for row in answer["choices"]], ["service_day", "month", "year"])
		self.assertEqual(answer["byId"]["service_day"]["amountNow"], 1)
		self.assertEqual(answer["annualPercent"], 10)

	def test_the_year_is_twelve_months_at_the_discount_less_one_month_of_the_offer(self):
		answer = self.choices()
		month, year = answer["byId"]["month"]["amountNow"], answer["byId"]["year"]["amountNow"]
		offer = answer["perMonth"] - month
		self.assertGreater(offer, 0)
		# The month now is rounded to the rand and its percents are taken off each unit, so it is a rand or two out
		# The owner's order (spec 048): 10% off all twelve months, then the free cut in full
		self.assertAlmostEqual(year, 12 * answer["perMonth"] * 0.9 - offer, delta=3)
		self.assertAlmostEqual(
			answer["byId"]["year"]["saving"], month + 11 * round(answer["perMonth"]) - year, delta=1
		)

	def test_the_discount_is_the_setting(self):
		answer = self.choices()
		offer = answer["yearWorking"]["offerDiscount"]
		before = answer["byId"]["year"]["amountNow"]
		frappe.db.set_single_value(SETTINGS, "annual_discount_percent", 20)
		after = self.choices()["byId"]["year"]["amountNow"]
		self.assertAlmostEqual(after, (before + offer) / 0.9 * 0.8 - offer, delta=1)

	def test_the_owners_example_12_months_less_10_percent_less_the_free_cut(self):
		lines = [{"item_code": "PKG-STANDARD", "rate": 740, "qty": 1}]
		working = sign_up_payment.get_year_working(lines, [], {"PKG-STANDARD": 140 / 740 * 100}, 12)
		self.assertEqual(
			(working["total"], working["annualDiscount"], working["offerDiscount"], working["amount"]),
			(8880, 888, 140, 7852),
		)

	def test_the_working_adds_up_to_the_year_and_names_the_free_cut(self):
		answer = self.choices(answers={})
		working, year = answer["yearWorking"], answer["byId"]["year"]["amountNow"]
		self.assertTrue(working["isFreeCut"])
		self.assertEqual(working["total"], flt(12 * answer["perMonth"], 2))
		self.assertEqual(
			flt(
				working["total"] - working["annualDiscount"] - working["offerDiscount"] + working["rounding"],
				2,
			),
			year,
		)
		self.assertLessEqual(abs(working["rounding"]), 0.5)
		self.assertEqual(answer["firstCutFree"], working["offerDiscount"])
		self.assertAlmostEqual(
			answer["byId"]["month"]["amountNow"], answer["perMonth"] - answer["firstCutFree"], delta=0.5
		)

	def test_another_first_month_discount_is_not_called_a_free_cut(self):
		# goal:green also earns the GreenCare deal, a free add-on
		answer = self.choices(answers={"goal": "green"})
		self.assertFalse(answer["yearWorking"]["isFreeCut"])
		self.assertEqual(answer["firstCutFree"], 0)

	def test_an_unknown_way_to_pay_is_refused_and_nothing_is_made(self):
		with self.assertRaises(frappe.ValidationError):
			self.sign_up(selection=self.selection(payment="later"))
		self.assertEqual(self.count_records(), (0, 0, 0))


class TestMonthNow(PaymentCase):
	def test_the_first_invoice_is_made_now_for_the_shown_amount(self):
		shown = self.choices()["byId"]["month"]["amountNow"]
		result = self.sign_up_paying("month")
		invoices = self.get_invoices(result["subscription"])
		self.assertEqual(len(invoices), 1)
		invoice = invoices[0]
		start = getdate(result["firstVisit"])
		self.assertEqual((invoice.posting_date, invoice.from_date), (start, start))
		# A first visit on the 29th to the 31st is billed at the end of the month (owner, 2026-11-30)
		is_month_end = start.day > billing_day.LAST_BILLING_DAY
		self.assertEqual(invoice.due_date, get_last_day(start) if is_month_end else start)
		self.assertEqual(flt(invoice.outstanding_amount), shown)
		self.assertEqual(result["amountNow"], shown)
		self.assertEqual(
			result["redirect"], f"/portal/account/payments/checkout?invoice={invoice.name}&first=1"
		)

	def test_the_first_visit_day_makes_no_second_invoice_and_the_next_month_does(self):
		result = self.sign_up_paying("month")
		subscription = frappe.get_doc("Subscription", result["subscription"])
		# Paid in the checkout in real life; ERPNext waits for an unpaid invoice otherwise
		subscription.generate_new_invoices_past_due_date = 1
		start = getdate(result["firstVisit"])
		self.assertEqual(getdate(subscription.current_invoice_start), add_months(start, 1))
		subscription.process(posting_date=start)
		self.assertEqual(len(self.get_invoices(subscription.name)), 1)
		subscription.process(posting_date=add_months(start, 1))
		invoices = self.get_invoices(subscription.name)
		self.assertEqual(len(invoices), 2)
		second = frappe.get_doc("Sales Invoice", invoices[1].name)
		# The offer's discount was the first invoice's only
		self.assertFalse(any(flt(item.discount_percentage) for item in second.items))

	def test_the_service_day_keeps_the_card_check(self):
		result = self.sign_up_paying("service_day")
		self.assertEqual(result["redirect"], offer_sign_up.CARD_PAGE)
		self.assertEqual((result["invoice"], result["amountNow"]), (None, 1))
		self.assertFalse(self.get_invoices(result["subscription"]))


class TestYearNow(PaymentCase):
	def test_the_subscription_bills_a_year_on_yearly_plans_with_a_month_on_each_row(self):
		monthly = self.choices()
		result = self.sign_up_paying("year")
		subscription = frappe.get_doc("Subscription", result["subscription"])
		self.assertEqual(
			{offer_subscription.get_plan_interval(row.plan) for row in subscription.plans}, {"Year"}
		)
		start = getdate(result["firstVisit"])
		self.assertEqual(getdate(subscription.current_invoice_start), add_months(start, 12))
		invoice = frappe.get_doc("Sales Invoice", result["invoice"])
		self.assertEqual(getdate(invoice.to_date), add_days(add_months(start, 12), -1))
		self.assertEqual(flt(invoice.outstanding_amount), monthly["byId"]["year"]["amountNow"])
		quantities = {row.plan: row.qty for row in subscription.plans}
		for item in invoice.items:
			self.assertIn(item.qty, [12 * qty for qty in quantities.values()])

	def test_the_next_year_has_only_the_annual_discount(self):
		result = self.sign_up_paying("year")
		subscription = frappe.get_doc("Subscription", result["subscription"])
		subscription.generate_new_invoices_past_due_date = 1
		make_fiscal_year(getdate(subscription.current_invoice_start))
		subscription.process(posting_date=getdate(subscription.current_invoice_start))
		second = frappe.get_doc("Sales Invoice", self.get_invoices(subscription.name)[1].name)
		self.assertFalse(any(flt(item.discount_percentage) for item in second.items))
		self.assertAlmostEqual(flt(second.discount_amount), flt(second.total) * 0.1, delta=0.01)

	def test_a_visit_on_a_yearly_plan_is_budgeted_like_a_monthly_one(self):
		result = self.sign_up_paying("year")
		visit = frappe.get_all(
			"Service Visit", filters={"subscription": result["subscription"]}, pluck="name", limit=1
		)
		if not visit:
			self.skipTest("No crew or target rate on this site, so no visits are made")
		budget = visit_budget.VisitBudget(frappe.get_doc("Service Visit", visit[0]))
		rows = budget.get_plan_rows()
		self.assertTrue(sum(budget.get_revenue_per_visit(row) for row in rows) > 0)

	def test_a_yearly_referrer_gets_twelve_months_of_the_discount(self):
		result = self.sign_up_paying("year")
		subscription = frappe.get_doc("Subscription", result["subscription"])
		with patch.object(offer_subscription, "get_months_per_invoice", return_value=1):
			month = referrals.get_standard_visit_total(subscription)
		self.assertAlmostEqual(referrals.get_standard_visit_total(subscription), 12 * month)

	def test_the_payment_choice_names_the_plan_interval(self):
		self.assertEqual(sign_up_payment.get_interval("year"), "Year")
		self.assertEqual(sign_up_payment.get_interval("month"), "Month")
