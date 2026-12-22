"""A one-line plan behaves as the many rows it replaces: the invoice, the portal price, referrals, discounts, visit
hours and visit tasks (spec 070 Phase 1)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, flt, getdate

from portal.services import (
	birthday_month,
	first_invoice_discount,
	package_options,
	plan_access,
	referrals,
	service_names,
	visit_tasks,
)
from portal.tests.package_utils import (
	FREQUENCIES,
	PACKAGES,
	make_invoice,
	make_line_plan,
	make_old_plan,
	make_property,
	setup_sold_items,
)
from portal.tests.test_offer_pricing import use_notes_rates


def get_first_visit(subscription: str):
	name = frappe.get_all(
		"Service Visit",
		filters={"subscription": subscription},
		pluck="name",
		order_by="scheduled_date asc",
		limit=1,
	)[0]
	return frappe.get_doc("Service Visit", name)


class TestOneLineAgainstManyRows(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		use_notes_rates()
		setup_sold_items()

	def make_both(self, package: str, frequency: str, label: str) -> tuple:
		frappe.set_user("Administrator")
		old = make_old_plan(*make_property(f"{label} old"), package, frequency)
		new = make_line_plan(*make_property(f"{label} new"), package, frequency)
		return frappe.get_doc("Subscription", old), frappe.get_doc("Subscription", new)

	def test_all_six_keep_the_price_the_referral_base_the_hours_and_the_tasks(self):
		for package in PACKAGES:
			for frequency in FREQUENCIES:
				with self.subTest(package=package, frequency=frequency):
					self.check_same(*self.make_both(package, frequency, f"Six {package} {frequency}"))

	def check_same(self, old, new):
		self.assertEqual(len(new.plans), 1)
		self.assertEqual(
			flt(plan_access.get_monthly_price(new), 2), flt(plan_access.get_monthly_price(old), 2)
		)
		self.assertEqual(
			flt(referrals.get_standard_visit_total(new), 2), flt(referrals.get_standard_visit_total(old), 2)
		)
		old_visit, new_visit = get_first_visit(old.name), get_first_visit(new.name)
		self.assertAlmostEqual(new_visit.visit_revenue, old_visit.visit_revenue, places=2)
		self.assertEqual(new_visit.budgeted_hours, old_visit.budgeted_hours)
		self.assertEqual(
			sorted(row.task for row in new_visit.tasks), sorted(row.task for row in old_visit.tasks)
		)
		# A later visit of the month leaves GreenCare out, in both shapes
		later = add_days(new_visit.scheduled_date, 7)
		self.assertEqual(
			sorted(visit_tasks.get_tasks(new.name, later)), sorted(visit_tasks.get_tasks(old.name, later))
		)

	def test_the_invoice_is_one_line_at_the_old_total(self):
		old, new = self.make_both("PKG-PREMIUM", "Weekly", "Invoice")
		old_invoice, invoice = make_invoice(old.name), make_invoice(new.name)
		self.assertEqual(len(invoice.items), 1)
		line = invoice.items[0]
		self.assertEqual(
			(line.item_code, line.qty, line.price_list_rate, line.discount_amount),
			(package_options.get_sold_item("PKG-PREMIUM", "Weekly"), 1, line.rate, 0),
		)
		self.assertEqual(line.description, "Premium Yard Maintenance - Weekly, 4 visits a month")
		self.assertEqual(invoice.grand_total, old_invoice.grand_total)
		shown = service_names.get_customer_lines(invoice)
		self.assertEqual([row.item_name for row in shown], ["Premium yard maintenance, weekly"])

	def test_a_free_first_cut_leaves_greencare_out(self):
		old, new = self.make_both("PKG-PREMIUM", "Weekly", "First cut")
		for subscription in (old, new):
			for row in subscription.plans:
				item = frappe.db.get_value("Subscription Plan", row.plan, "item")
				if "GREENCARE" not in item:
					frappe.db.set_value(
						"Subscription Plan Detail", row.name, first_invoice_discount.FIELD, 25
					)
		old_invoice, invoice = make_invoice(old.name), make_invoice(new.name)
		self.assertLess(invoice.grand_total, invoice.total + invoice.items[0].discount_amount)
		# Within the cents that rounding every slice's rate used to lose
		self.assertAlmostEqual(invoice.grand_total, old_invoice.grand_total, delta=2)

	def test_the_birthday_month_halves_the_visits_only(self):
		old, new = self.make_both("PKG-PREMIUM", "Weekly", "Birthday")
		start = getdate(new.current_invoice_start)
		totals = []
		for subscription in (old, new):
			frappe.db.set_value("Subscription", subscription.name, "start_date", add_months(start, -7))
			frappe.db.set_value("User", "one-line@example.com", "birth_date", start.replace(year=1990))
			self.assertTrue(birthday_month.has_premium(frappe.get_doc("Subscription", subscription.name)))
			totals.append(make_invoice(subscription.name).grand_total)
		# R2 456 less half of the R1 916 the visits cost; GreenCare's R540 stays whole
		self.assertEqual(totals[1], 1498)
		# Many rows took R9.60 more: half of a rate such as R0.55 is rounded up to R0.28 on 1 600 m²
		self.assertAlmostEqual(totals[0], totals[1], delta=10)
