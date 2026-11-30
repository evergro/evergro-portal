"""A subscription's first invoice with once-off work on it (spec 009, Decision 15): the checkout shows today's
total and the monthly amount apart, so staff need not make a second invoice for the cleanup."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate
from frappe_paystack.api import make_payment_link, record_consent, validate_payment_link

from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_plan, make_service_item, make_subscription

PLAN_ITEM = "Test Weekly Lawn Care Sub"
CLEANUP_ITEM = "Test Garden Cleanup"


def first_invoice(customer: str, subscription: str | None, cleanup: float = 1500) -> str:
	"""The subscription's first invoice, with a once-off cleanup added before it was submitted."""
	items = [{"item_code": PLAN_ITEM, "qty": 1, "rate": 800}]
	if cleanup:
		items.append({"item_code": make_service_item(CLEANUP_ITEM), "qty": 1, "rate": cleanup})
	invoice = frappe.get_doc(
		{
			"doctype": "Sales Invoice",
			"customer": customer,
			"company": frappe.defaults.get_global_default("company"),
			"due_date": nowdate(),
			"subscription": subscription,
			"items": items,
		}
	).insert(ignore_permissions=True)
	invoice.submit()
	return invoice.name


class TestSubscriptionCheckout(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("subscription-checkout@example.com", "Subscription Checkout")
		make_service_item(PLAN_ITEM)
		cls.plan = make_plan("Test Weekly Lawn Care Sub R800", PLAN_ITEM, monthly_cost=800)

	def page(self, invoice: str) -> dict:
		reference = make_payment_link(frappe.get_doc("Sales Invoice", invoice)).rsplit("/", 1)[-1]
		return reference, validate_payment_link(reference)

	def test_today_is_the_whole_invoice_and_the_month_is_the_plan(self):
		_reference, data = self.page(
			first_invoice(self.customer, make_subscription(self.customer, self.plan))
		)
		self.assertEqual(data["payment_amount"], 2300)
		self.assertEqual(data["monthly_text"], frappe.utils.fmt_money(800, currency="ZAR"))
		self.assertEqual(data["period_text"], "a month")
		self.assertEqual(
			{line["name"]: line["recurring"] for line in data["lines"]}, {PLAN_ITEM: 1, CLEANUP_ITEM: 0}
		)

	def test_the_subscription_discount_lowers_the_monthly_amount(self):
		subscription = make_subscription(self.customer, self.plan)
		frappe.db.set_value("Subscription", subscription, "additional_discount_percentage", 10)
		_reference, data = self.page(first_invoice(self.customer, subscription))
		self.assertEqual(data["monthly_text"], frappe.utils.fmt_money(720, currency="ZAR"))

	def test_a_plain_invoice_has_no_monthly_amount(self):
		_reference, data = self.page(first_invoice(self.customer, None))
		self.assertNotIn("monthly_text", data)
		self.assertEqual(data["variant"], "one_off")

	def test_the_consent_the_customer_ticks_names_both_amounts(self):
		reference, data = self.page(first_invoice(self.customer, make_subscription(self.customer, self.plan)))
		today, monthly = (
			frappe.utils.fmt_money(2300, currency="ZAR"),
			frappe.utils.fmt_money(800, currency="ZAR"),
		)
		self.assertIn(f"{today} now, then {monthly} a month", data["consent_text"])
		record_consent(reference, save_card=1, consent=1)
		self.assertEqual(
			frappe.db.get_value("Paystack Payment Log", reference, "consent_text"), data["consent_text"]
		)
