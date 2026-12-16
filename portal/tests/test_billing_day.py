"""One billing day per customer (spec 016, Phase 1): subscription invoices fall due on it."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import getdate

from portal.services.billing_day import END_OF_MONTH, next_billing_date
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_plan, make_service_item, make_subscription


class TestNextBillingDate(FrappeTestCase):
	def test_posting_before_the_day_is_due_that_month(self):
		self.assertEqual(next_billing_date("2026-03-01", 25), getdate("2026-03-25"))

	def test_posting_on_the_day_is_due_that_day(self):
		self.assertEqual(next_billing_date("2026-03-25", 25), getdate("2026-03-25"))

	def test_posting_after_the_day_is_due_next_month(self):
		self.assertEqual(next_billing_date("2026-03-26", 25), getdate("2026-04-25"))

	def test_the_year_rolls_over(self):
		self.assertEqual(next_billing_date("2026-12-30", 28), getdate("2027-01-28"))

	def test_day_28_exists_in_every_month(self):
		self.assertEqual(next_billing_date("2026-01-31", 28), getdate("2026-02-28"))


class TestEndOfMonth(FrappeTestCase):
	def test_january_ends_on_the_31st(self):
		self.assertEqual(next_billing_date("2026-01-10", END_OF_MONTH), getdate("2026-01-31"))

	def test_february_ends_on_the_28th_in_a_common_year(self):
		self.assertEqual(next_billing_date("2026-02-10", END_OF_MONTH), getdate("2026-02-28"))

	def test_february_ends_on_the_29th_in_a_leap_year(self):
		self.assertEqual(next_billing_date("2028-02-10", END_OF_MONTH), getdate("2028-02-29"))

	def test_april_ends_on_the_30th(self):
		self.assertEqual(next_billing_date("2026-04-10", END_OF_MONTH), getdate("2026-04-30"))

	def test_posting_on_the_last_day_is_due_that_day(self):
		self.assertEqual(next_billing_date("2026-04-30", END_OF_MONTH), getdate("2026-04-30"))

	def test_the_year_rolls_over_after_the_last_day(self):
		self.assertEqual(next_billing_date("2026-12-31", END_OF_MONTH), getdate("2026-12-31"))

	def test_a_day_the_month_lacks_falls_on_its_last_day(self):
		self.assertEqual(next_billing_date("2026-02-01", 30), getdate("2026-02-28"))


class TestSubscriptionInvoiceDueDate(FrappeTestCase):
	def setUp(self):
		# The invoice period is in the future, which ERPNext's pro rata turns into a negative total
		frappe.db.set_single_value("Subscription Settings", "prorate", 0)
		self.customer = make_customer_with_login("billing-day@example.com", "Billing Day")
		self.clear_payment_terms()
		make_service_item("Test Billing Day Lawn")
		self.plan = make_plan("Test Billing Day Lawn R800", "Test Billing Day Lawn", monthly_cost=800)

	def clear_payment_terms(self):
		"""Payment terms on the customer, its group or the company cap the due date, and these tests set their own."""
		customer_group = frappe.db.get_value("Customer", self.customer, "customer_group")
		company = frappe.defaults.get_global_default("company")
		for doctype, name in (
			("Customer", self.customer),
			("Customer Group", customer_group),
			("Company", company),
		):
			frappe.db.set_value(doctype, name, "payment_terms", None)
			frappe.clear_document_cache(doctype, name)

	def make_invoice(self, days_until_due: int = 0, billing_day: int | None = None):
		frappe.db.set_value("Customer", self.customer, "custom_billing_day", billing_day)
		subscription = frappe.get_doc("Subscription", make_subscription(self.customer, self.plan))
		subscription.days_until_due = days_until_due
		subscription.submit_invoice = 0
		subscription.save(ignore_permissions=True)
		return subscription.create_invoice()

	def test_invoice_is_due_on_the_billing_day(self):
		invoice = self.make_invoice(billing_day=25)
		self.assertEqual(invoice.due_date, next_billing_date(invoice.posting_date, 25))
		self.assertEqual(
			[(row.due_date, row.invoice_portion) for row in invoice.payment_schedule],
			[(invoice.due_date, 100)],
		)

	def test_billing_day_beats_days_until_due(self):
		invoice = self.make_invoice(days_until_due=3, billing_day=25)
		self.assertEqual(invoice.due_date, next_billing_date(invoice.posting_date, 25))
		self.assertEqual(len(invoice.payment_schedule), 1)

	def test_without_a_billing_day_the_subscription_decides(self):
		invoice = self.make_invoice(days_until_due=3)
		self.assertEqual(invoice.due_date, frappe.utils.add_days(invoice.posting_date, 3))

	def test_billing_day_beyond_the_customer_payment_terms_still_saves(self):
		frappe.db.set_value("Customer", self.customer, "payment_terms", "Due on Receipt")
		frappe.clear_document_cache("Customer", self.customer)
		invoice = self.make_invoice(billing_day=28)
		self.assertEqual(invoice.due_date, next_billing_date(invoice.posting_date, 28))
		self.assertTrue(invoice.ignore_default_payment_terms_template)

	def test_saving_again_does_not_move_the_due_date(self):
		invoice = self.make_invoice(billing_day=25)
		frappe.db.set_value("Customer", self.customer, "custom_billing_day", 10)
		invoice = frappe.get_doc("Sales Invoice", invoice.name)
		original = invoice.due_date
		invoice.remarks = "saved again"
		invoice.save(ignore_permissions=True)
		self.assertEqual(invoice.due_date, original)

	def test_invoice_without_a_subscription_is_not_touched(self):
		frappe.db.set_value("Customer", self.customer, "custom_billing_day", 25)
		from portal.tests.payment_utils import make_invoice

		name = make_invoice(self.customer, submit=False, due_in=3)
		invoice = frappe.get_doc("Sales Invoice", name)
		self.assertEqual(invoice.due_date, frappe.utils.add_days(invoice.posting_date, 3))
