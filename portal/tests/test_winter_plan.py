"""A business that pays per visit, weekly in summer and every two weeks in winter (spec 076)."""

import frappe
from frappe.utils import add_days, getdate

from portal.services import (
	offer_subscription,
	package_migration,
	package_price,
	plan_figures,
	price_notice,
	rate_card,
	subscription_discount,
	winter_plan,
)
from portal.services.area_pricing import SETTINGS
from portal.tests.package_utils import make_invoice, make_property
from portal.tests.test_property_packages import ESTATE, LEGACY, YARD, PropertyCase
from portal.tests.visit_utils import make_plan, make_service_item, make_subscription

WEEKLY, BIWEEKLY = "PKG-PROPERTY-STANDARD-WEEKLY", "PKG-PROPERTY-STANDARD-BIWEEKLY"
OLD_BUSINESS = "SRV-MAINT-PROP-WEEKLY"


class WinterCase(PropertyCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_service_item(OLD_BUSINESS)

	def set_winter(self, first, last) -> None:
		settings = frappe.get_doc(SETTINGS)
		frappe.db.set_single_value(
			SETTINGS, {"winter_starts_on": getdate(first), "winter_ends_on": getdate(last)}
		)
		settings.clear_cache()

	def make_per_visit(self) -> str:
		"""As production's: one visit a week, billed every week, on an older Item."""
		customer, address = make_property(f"N3 {frappe.generate_hash(length=6)}", "migration@example.com")
		plan = make_plan(f"N3 {frappe.generate_hash(length=6)}", OLD_BUSINESS, 1900, visits_per_month=1)
		frappe.db.set_value("Subscription Plan", plan, "billing_interval", "Week")
		frappe.clear_document_cache("Subscription Plan", plan)
		name = make_subscription(customer, plan, service_address=address)
		frappe.db.set_value(
			"Subscription", name, "generate_invoice_at", "Beginning of the current subscription period"
		)
		self.mine.append(name)
		return name

	def make_moved(self) -> str:
		name = self.make_per_visit()
		frappe.db.set_value("Subscription", name, package_migration.MAPPING, WEEKLY)
		self.assertEqual(self.run_tool()[name]["result"], "Move")
		frappe.db.set_value("Subscription", name, winter_plan.FIELD, 1)
		return name

	def get_next(self, name: str) -> tuple:
		"""(Item, days in the period, the next invoice's total)."""
		doc = frappe.get_doc("Subscription", name)
		days = (getdate(doc.current_invoice_end) - getdate(doc.current_invoice_start)).days + 1
		return rate_card.get_sold_item(doc), days, plan_figures.make_unsaved_invoice(doc).total


class TestPaidPerVisit(WinterCase):
	def test_it_moves_to_the_business_package_at_the_same_price_a_visit(self):
		name = self.make_per_visit()
		before = plan_figures.get_figures(name)
		frappe.db.set_value("Subscription", name, package_migration.MAPPING, WEEKLY)
		row = self.run_tool()[name]
		self.assertEqual((row["result"], row["note"]), ("Move", ""))
		after = plan_figures.get_figures(name)
		self.assertEqual(plan_figures.get_differences(before, after, is_same_work=False), [])
		self.assertEqual((after["total"], after["visit_revenue"], after["visits"]), (1900, 1900, 4))
		self.assertEqual(self.get_next(name), (WEEKLY, 7, 1900))
		invoice = make_invoice(name)
		self.assertEqual([(line.qty, line.rate) for line in invoice.items], [(1, 1900)])
		self.assertIn("1 visit", invoice.items[0].description)

	def test_a_discount_a_month_is_shared_over_the_visits(self):
		name = self.make_moved()
		frappe.db.set_value("Subscription", name, "custom_discount_amount", 400)
		self.assertEqual(plan_figures.get_figures(name)["grand_total"], 1800)

	def test_a_new_price_starts_with_a_period_and_the_year_discount_stays_away(self):
		name = self.make_moved()
		doc = frappe.get_doc("Subscription", name)
		start = getdate(doc.current_invoice_start)
		for days, expected in ((-3, 0), (0, 0), (1, 7), (14, 14)):
			first = price_notice.get_first_day(doc, add_days(start, days))
			self.assertEqual(first, add_days(start, expected))
		frappe.db.set_single_value(SETTINGS, "annual_discount_percent", 10)
		self.assertEqual(plan_figures.get_figures(name)["grand_total"], 1900)

	def test_the_seed_makes_each_plan_once(self):
		filters = {"item": ["like", "PKG-PROPERTY-%"], "billing_interval": "Week"}
		self.assertEqual(frappe.db.count("Subscription Plan", filters), 6)
		offer_subscription.seed_visit_plans()
		self.assertEqual(frappe.db.count("Subscription Plan", filters), 6)
		self.assertFalse(
			frappe.db.count("Subscription Plan", {"item": ["like", "PKG-YARD-%"], "billing_interval": "Week"})
		)


class TestSwitch(WinterCase):
	def test_winter_and_summer_at_the_same_price_a_visit(self):
		name = self.make_moved()
		start = getdate(frappe.db.get_value("Subscription", name, "current_invoice_start"))
		self.set_winter(add_days(start, -10), add_days(start, 30))
		winter_plan.switch_plans()
		self.assertEqual(self.get_next(name), (BIWEEKLY, 14, 1900))
		self.assertEqual(getdate(frappe.db.get_value("Subscription", name, "current_invoice_start")), start)
		winter_plan.switch_plans()
		self.assertEqual(self.get_next(name), (BIWEEKLY, 14, 1900))
		self.set_winter(add_days(start, -60), add_days(start, -30))
		winter_plan.switch_plans()
		self.assertEqual(self.get_next(name), (WEEKLY, 7, 1900))

	def test_a_site_without_a_visit_day_still_changes(self):
		"""Production's two sites have no Route Zone and no visits in the schedule."""
		for makes_visits in (0, 1):
			with self.subTest(makes_visits=makes_visits):
				name = self.make_moved()
				doc = frappe.get_doc("Subscription", name)
				frappe.db.set_value("Address", doc.custom_service_address, "custom_route_zone", None)
				frappe.db.set_value("Subscription", name, "custom_create_service_visits", makes_visits)
				start = doc.current_invoice_start
				self.set_winter(add_days(start, -1), add_days(start, 1))
				winter_plan.switch_plans()
				self.assertEqual(self.get_next(name), (BIWEEKLY, 14, 1900))
				self.assertFalse(frappe.db.count("Service Visit", {"subscription": name}))

	def test_a_raised_price_goes_along(self):
		name = self.make_moved()
		doc = frappe.get_doc("Subscription", name)
		package_price.set_price(
			WEEKLY,
			doc.party,
			doc.custom_service_address,
			8000,
			visit_amount=8000,
			referral_base=8000,
			reason="Raised",
		)
		self.set_winter(add_days(doc.current_invoice_start, -1), add_days(doc.current_invoice_start, 1))
		winter_plan.switch_plans()
		self.assertEqual(self.get_next(name), (BIWEEKLY, 14, 2000))
		price = rate_card.get_price(frappe.get_doc("Subscription", name), BIWEEKLY)
		self.assertEqual((price.price_list_rate, price.custom_price_source), (4000, "Custom"))

	def test_only_a_ticked_plan_with_no_change_waiting(self):
		unticked, waiting = self.make_moved(), self.make_moved()
		frappe.db.set_value("Subscription", unticked, winter_plan.FIELD, 0)
		frappe.db.set_value("Subscription", waiting, "custom_pending_change", "[]")
		self.set_winter("2026-01-01", "2026-12-31")
		winter_plan.switch_plans()
		self.assertEqual([self.get_next(name)[0] for name in (unticked, waiting)], [WEEKLY, WEEKLY])

	def test_the_dates_repeat_every_year_and_may_cross_new_year(self):
		self.set_winter("2026-06-01", "2026-09-21")
		days = ("2027-05-31", "2027-06-01", "2030-09-21", "2030-09-22")
		self.assertEqual([winter_plan.is_winter(day) for day in days], [False, True, True, False])
		self.set_winter("2026-11-15", "2026-02-10")
		days = ("2027-11-14", "2027-12-31", "2028-02-10", "2028-02-11")
		self.assertEqual([winter_plan.is_winter(day) for day in days], [False, True, True, False])


class TestChooseStandard(WinterCase):
	def make_old(self, item: str, visits: int) -> str:
		customer, address = make_property(f"Old {frappe.generate_hash(length=6)}", "migration@example.com")
		plan = make_plan(f"Old {frappe.generate_hash(length=6)}", item, 200, visits_per_month=visits)
		name = make_subscription(customer, plan, service_address=address)
		self.mine.append(name)
		return name

	def test_a_home_a_business_and_the_visits_they_have(self):
		names = {
			self.make_old(LEGACY, 4): YARD,
			self.make_old(LEGACY, 2): "PKG-YARD-STANDARD-BIWEEKLY",
			self.make_old(ESTATE, 4): WEEKLY,
			self.make_old(OLD_BUSINESS, 2): BIWEEKLY,
			self.make_per_visit(): WEEKLY,
			self.make_old(LEGACY, 1): None,
		}
		self.assertEqual(package_migration.choose_standard(), names)
		field = package_migration.MAPPING
		self.assertFalse(any(frappe.db.get_value("Subscription", name, field) for name in names))
		kept = next(iter(names))
		frappe.db.set_value("Subscription", kept, field, "PKG-YARD-PREMIUM-WEEKLY")
		package_migration.choose_standard(0)
		for name, item in {**names, kept: "PKG-YARD-PREMIUM-WEEKLY"}.items():
			self.assertEqual(frappe.db.get_value("Subscription", name, field), item)
