"""The visit count on a subscription invoice (spec 061 Decision 26)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, getdate

from portal.services import invoice_visits, missing_visits
from portal.tests.plan_utils import SERVICE_VISIT, make_running_plan, set_closure

EMAIL = "invoice-visits@example.com"
SETTINGS = "Evergro Portal Settings"


class TestInvoiceVisits(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value(SETTINGS, "service_visit_weeks_ahead", 6)
		self.customer, self.address, self.name = make_running_plan(EMAIL, "1 Invoice Visits Road")

	def tearDown(self):
		frappe.db.delete("Service Closure", {"parent": SETTINGS})

	def make_invoice(self, start, end):
		"""An unsaved subscription invoice for the period, to pass through the hook alone."""
		invoice = frappe.new_doc("Sales Invoice")
		invoice.update({"subscription": self.name, "from_date": start, "to_date": end})
		invoice.append(
			"items", {"item_code": "SVC-PAUSE-FEE", "description": "Lawn care", "qty": 1, "rate": 1}
		)
		invoice_visits.add_visit_count(invoice)
		return invoice

	def bill_today(self) -> str:
		"""The subscription's invoice for a period that starts today, the way the daily job makes it."""
		today = getdate()
		frappe.db.set_value(
			"Subscription",
			self.name,
			{
				"start_date": today,
				"current_invoice_start": today,
				"current_invoice_end": add_days(add_months(today, 1), -1),
			},
		)
		frappe.get_doc("Subscription", self.name).process(today)
		return frappe.db.get_value(
			"Sales Invoice", {"subscription": self.name}, "name", order_by="creation desc"
		)

	def get_description(self, invoice: str) -> str:
		return frappe.get_doc("Sales Invoice", invoice).items[0].description

	def test_the_invoice_says_how_many_visits_the_period_holds_and_how_many_were_delivered(self):
		frappe.db.set_value(SERVICE_VISIT, {"subscription": self.name}, "status", "Completed")
		description = self.get_description(self.bill_today())
		subscription = frappe.get_doc("Subscription", self.name)
		expected = len(missing_visits.get_expected_days(subscription, getdate(), add_months(getdate(), 1)))
		self.assertGreaterEqual(expected, 4)
		self.assertIn(f"{expected} visits this billing period.", description)
		self.assertIn("visits delivered so far this year.", description)
		self.assertEqual(description.count("visits this billing period."), 1)

	def test_a_period_inside_the_winter_rest_says_so_and_the_price_stays(self):
		set_closure(add_days(getdate(), -1), add_days(getdate(), 40))
		line = self.make_invoice(getdate(), add_days(getdate(), 30)).items[0].description
		self.assertIn("No visits this billing period, because of our winter rest.", line)

	def test_a_period_part_inside_the_winter_rest_counts_only_the_open_days(self):
		start, end = getdate(), add_months(getdate(), 1)
		full = len(missing_visits.get_expected_days(frappe.get_doc("Subscription", self.name), start, end))
		set_closure(add_days(start, 10), add_days(start, 17))
		line = self.make_invoice(start, end).items[0].description
		self.assertIn(f"{full - 1} visits this billing period.", line)

	def test_a_paused_period_gets_no_count(self):
		frappe.db.set_value(
			"Subscription",
			self.name,
			{"custom_paused_from": add_days(getdate(), -1), "custom_paused_until": add_days(getdate(), 40)},
		)
		line = self.make_invoice(getdate(), add_days(getdate(), 30)).items[0].description
		self.assertEqual(line, "Lawn care")

	def test_a_plan_with_no_service_address_still_gets_its_invoice(self):
		frappe.db.set_value("Subscription", self.name, "custom_service_address", None)
		line = self.make_invoice(getdate(), add_days(getdate(), 30)).items[0].description
		self.assertEqual(line, "Lawn care")
