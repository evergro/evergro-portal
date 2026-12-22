"""The visit budget of a package subscription with many plan lines (spec 028 Decision 12)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.services import offer_subscription, property_quotation, visits
from portal.tests.test_offer_subscription import make_priced_property
from portal.tests.visit_utils import make_visit


class TestPackageVisitBudget(FrappeTestCase):
	def setUp(self):
		self.customer, self.address = make_priced_property(
			"visit-budget-package@example.com", "46 Plan Street"
		)
		for subscription in frappe.get_all(
			"Subscription", {"custom_service_address": self.address}, pluck="name"
		):
			frappe.db.delete("Service Visit", {"subscription": subscription})
			frappe.delete_doc("Subscription", subscription, force=True)
		frappe.db.set_value("Item", "PKG-PREMIUM", "custom_target_hourly_rate", 200)
		lines = property_quotation.get_lines(
			frappe.get_doc("Address", self.address), "PKG-PREMIUM", "Weekly", []
		)
		self.subscription = offer_subscription.make_subscription(
			self.customer, self.address, lines, add_days(nowdate(), 60), ignore_permissions=True
		)["subscription"]

	def test_a_weekly_visit_earns_the_weekly_lines_only_and_its_service_is_the_item_sold(self):
		visit = make_visit(self.customer, self.address, subscription=self.subscription)
		self.assertEqual(visit.service, "PKG-YARD-PREMIUM-WEEKLY")
		# R479 a visit (the worked example); GreenCare's R540 a month is not this visit
		self.assertAlmostEqual(visit.visit_revenue, 479)
		self.assertAlmostEqual(visit.budgeted_hours, 2.4, places=2)

	def test_the_schedule_filter_names_a_package_once_after_its_frequency_changed(self):
		weekly = make_visit(self.customer, self.address, subscription=self.subscription).name
		older = make_visit(self.customer, self.address, scheduled_date=add_days(nowdate(), -7)).name
		frappe.db.set_value("Service Visit", older, "service", "PKG-YARD-PREMIUM-BIWEEKLY")
		[service] = visits.get_services(self.customer)
		self.assertEqual(service["name"], "Premium yard maintenance")
		found = {visit["id"] for visit in visits.list_visits(self.customer, service=service["id"])}
		self.assertEqual(found, {weekly, older})

	def test_a_small_lawn_earns_the_call_out_minimum(self):
		frappe.delete_doc("Subscription", self.subscription, force=True)
		frappe.db.set_value(
			"Address", self.address, {"custom_lawn_area": 100, "custom_paving_area": 0, "custom_beds_area": 0}
		)
		lines = property_quotation.get_lines(
			frappe.get_doc("Address", self.address), "PKG-ESSENTIAL", "Weekly", []
		)
		subscription = offer_subscription.make_subscription(
			self.customer, self.address, lines, add_days(nowdate(), 60), ignore_permissions=True
		)["subscription"]
		frappe.db.set_value("Item", "PKG-ESSENTIAL", "custom_target_hourly_rate", 250)
		visit = make_visit(self.customer, self.address, subscription=subscription)
		self.assertAlmostEqual(visit.visit_revenue, 250)
