"""Live plans move to one line and bill the same to the cent (spec 070 Phase 5)."""

import json
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_months, getdate

from portal.services import (
	first_invoice_discount,
	offer_subscription,
	package_migration,
	plan_figures,
	rate_card,
)
from portal.tests.package_utils import (
	get_old_lines,
	make_invoice,
	make_old_plan,
	make_property,
	setup_sold_items,
)
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_property_quotation import set_drawing
from portal.tests.visit_utils import make_address

ADD_ON = "SRV-POOP-SCOOP-ADDON"


class MigrationCase(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		use_notes_rates()
		setup_sold_items()

	def setUp(self):
		frappe.set_user("Administrator")
		self.mine = []
		# Only this test's plans: a test site's own old plans are not its business
		self.enterContext(
			patch.object(
				package_migration,
				"get_plans_to_move",
				side_effect=lambda: [
					plan
					for name in self.mine
					if package_migration.is_old_shape(plan := frappe.get_doc("Subscription", name))
				],
			)
		)

	def make(self, package: str = "PKG-STANDARD", frequency: str = "Weekly", drawing: tuple = ()) -> str:
		customer, address = make_property(f"Move {frappe.generate_hash(length=6)}", "migration@example.com")
		if drawing:
			set_drawing(address, *drawing)
		name = make_old_plan(customer, address, package, frequency)
		self.mine.append(name)
		return name

	def make_yearly(self) -> str:
		customer, address = make_property(f"Move {frappe.generate_hash(length=6)}", "migration@example.com")
		lines = get_old_lines(address, "PKG-PREMIUM", "Weekly")
		start = offer_subscription.get_start_dates(address, 1)[0]
		result = offer_subscription.make_subscription(customer, address, lines, start, interval="Year")
		self.mine.append(result["subscription"])
		return result["subscription"]

	def run_tool(self, is_dry_run: int = 0) -> dict:
		return {row["subscription"]: row for row in package_migration.run(is_dry_run)}

	def get_state(self, name: str) -> tuple:
		doc = frappe.get_doc("Subscription", name)
		return (
			[(row.plan, row.qty) for row in doc.plans],
			frappe.db.count("Item Price", {"customer": doc.party}),
			frappe.get_all("Service Visit", {"subscription": name}, ["name", "service"], order_by="name asc"),
		)


class TestMove(MigrationCase):
	def test_every_shape_bills_the_same(self):
		names = {
			"weekly": self.make(),
			"biweekly": self.make(frequency="Fortnightly"),
			"premium": self.make("PKG-PREMIUM"),
			"minimum": self.make("PKG-ESSENTIAL", drawing=(40, 0, 0)),
			"yearly": self.make_yearly(),
			"paused": self.make(),
			"referral": self.make(),
		}
		start = getdate(frappe.db.get_value("Subscription", names["paused"], "current_invoice_start"))
		frappe.db.set_value(
			"Subscription",
			names["paused"],
			{"custom_paused_from": start, "custom_paused_until": add_months(start, 1)},
		)
		frappe.db.set_value("Subscription", names["referral"], "additional_discount_amount", 123.45)
		before = {name: plan_figures.get_figures(name) for name in names.values()}
		rows = self.run_tool()
		for label, name in names.items():
			with self.subTest(plan=label):
				self.assertEqual((rows[name]["result"], rows[name]["note"]), ("Move", ""))
				doc = frappe.get_doc("Subscription", name)
				self.assertEqual([row.qty for row in doc.plans], [1])
				self.assertTrue(rate_card.get_sold_item(doc))
				self.assertEqual(plan_figures.get_figures(name), before[name])

	def test_two_properties_of_one_customer_keep_their_own_price(self):
		small = self.make(drawing=(300, 0, 0))
		customer, first = frappe.db.get_value("Subscription", small, ["party", "custom_service_address"])
		second = make_address(customer, "Second property", "Other")
		set_drawing(second, 900, 0, 50)
		zone = frappe.db.get_value("Address", first, "custom_route_zone")
		frappe.db.set_value("Address", second, "custom_route_zone", zone)
		large = make_old_plan(customer, second, "PKG-STANDARD", "Weekly")
		self.mine.append(large)
		before = [plan_figures.get_figures(name) for name in (small, large)]
		self.run_tool()
		self.assertEqual([plan_figures.get_figures(name) for name in (small, large)], before)
		self.assertNotEqual(before[0]["total"], before[1]["total"])

	def test_the_figures_are_the_ones_the_real_invoice_bills(self):
		name = self.make("PKG-PREMIUM")
		frappe.db.set_value("Subscription", name, "additional_discount_amount", 100)
		expected = plan_figures.get_figures(name)
		self.run_tool()
		invoice = make_invoice(name)
		self.assertEqual((invoice.total, invoice.grand_total), (expected["total"], expected["grand_total"]))
		self.assertEqual(len(invoice.items), 1)

	def test_the_source_says_whether_it_is_the_rate_card(self):
		on_card, off_card = self.make(), self.make()
		plan = frappe.get_doc("Subscription", off_card)
		row = next(row for row in plan.plans if package_migration.get_item(row) == "CHG-CALLOUT")
		frappe.db.set_value("Subscription Plan Detail", row.name, "qty", row.qty + 1000)
		self.run_tool()
		for name, source in ((on_card, "Rate card"), (off_card, "Custom")):
			doc = frappe.get_doc("Subscription", name)
			price = rate_card.get_price(doc, rate_card.get_sold_item(doc))
			self.assertEqual(price.custom_price_source, source)
		reason = frappe.db.get_value("Item Price", price.name, "custom_reason")
		self.assertEqual(reason, "Price at migration, differs from the rate card by R10.00")

	def test_add_ons_and_the_customer_are_left_alone(self):
		name = self.make()
		plan = (
			offer_subscription.get_plan(ADD_ON, 1)
			or frappe.get_all(
				"Subscription Plan", {"item": ["in", self.get_add_ons()]}, pluck="name", order_by="name asc"
			)[0]
		)
		doc = frappe.get_doc("Subscription", name)
		doc.append("plans", {"plan": plan, "qty": 2})
		doc.save()
		logs = frappe.db.count("Notification Log", {"type": "Plan Changed"})
		self.assertEqual(self.run_tool()[name]["result"], "Move")
		doc.reload()
		self.assertEqual([(row.plan, row.qty) for row in doc.plans][1:], [(plan, 2)])
		self.assertEqual(frappe.db.count("Notification Log", {"type": "Plan Changed"}), logs)

	def get_add_ons(self) -> list[str]:
		return frappe.get_all("Item", {"item_group": "Offer Add-ons", "stock_uom": "Month"}, pluck="name")

	def test_upcoming_visits_name_the_item_sold_and_finished_ones_stay(self):
		name = self.make()
		visits = frappe.get_all(
			"Service Visit", {"subscription": name}, pluck="name", order_by="scheduled_date asc"
		)
		frappe.db.set_value("Service Visit", visits[0], "status", "Completed")
		self.run_tool()
		services = [frappe.db.get_value("Service Visit", visit, "service") for visit in visits]
		self.assertEqual(services[0], "PKG-STANDARD")
		self.assertEqual(set(services[1:]), {"PKG-YARD-STANDARD-WEEKLY"})


class TestNothingWritten(MigrationCase):
	def test_a_dry_run_writes_nothing(self):
		name = self.make()
		before = self.get_state(name)
		self.assertEqual(self.run_tool(1)[name]["result"], "Move")
		self.assertEqual(self.get_state(name), before)

	def test_one_cent_on_one_plan_stops_them_all(self):
		good, bad = self.make(), self.make()
		before = {name: self.get_state(name) for name in (good, bad)}
		real = package_migration.get_price

		def get_price(subscription, item):
			price = real(subscription, item)
			return {**price, "rate": price["rate"] + 0.01} if subscription.name == bad else price

		with patch.object(package_migration, "get_price", side_effect=get_price):
			rows = self.run_tool()
		self.assertEqual((rows[good]["result"], rows[bad]["result"]), ("Move", "Differs"))
		self.assertEqual({name: self.get_state(name) for name in (good, bad)}, before)

	def test_a_second_run_finds_nothing(self):
		name = self.make()
		self.run_tool()
		state = self.get_state(name)
		self.assertEqual(self.run_tool(), {})
		self.assertEqual(self.get_state(name), state)


class TestWait(MigrationCase):
	def assert_waits(self, name: str, reason: str):
		before = self.get_state(name)
		row = self.run_tool()[name]
		self.assertEqual(row["result"], "Wait")
		self.assertIn(reason, row["note"])
		self.assertEqual(self.get_state(name), before)

	def test_a_pending_change(self):
		name = self.make()
		frappe.db.set_value("Subscription", name, "custom_pending_change", json.dumps([]))
		self.assert_waits(name, "change is waiting")

	def test_a_first_invoice_discount_not_used_yet(self):
		name = self.make()
		row = frappe.get_doc("Subscription", name).plans[0].name
		frappe.db.set_value("Subscription Plan Detail", row, first_invoice_discount.FIELD, 25)
		self.assert_waits(name, "first invoice")

	def test_no_service_address(self):
		name = self.make()
		frappe.db.set_value("Subscription", name, "custom_service_address", None)
		self.assert_waits(name, "Service Address")

	def test_a_row_it_does_not_know(self):
		name = self.make()
		doc = frappe.get_doc("Subscription", name)
		plan = frappe.copy_doc(frappe.get_doc("Subscription Plan", doc.plans[0].plan))
		plan.update({"plan_name": f"Odd {name}", "item": "SRV-CLEANUP"})
		plan.insert()
		frappe.db.set_value("Item", "SRV-CLEANUP", "item_group", "Services")
		doc.append("plans", {"plan": plan.name, "qty": 1})
		doc.save()
		self.assert_waits(name, "SRV-CLEANUP")

	def test_the_birthday_month_of_premium(self):
		name = self.make("PKG-PREMIUM")
		start = getdate(frappe.db.get_value("Subscription", name, "current_invoice_start"))
		frappe.db.set_value("Subscription", name, "start_date", add_months(start, -7))
		frappe.db.set_value("User", "migration@example.com", "birth_date", start.replace(year=1990))
		self.assert_waits(name, "birthday")
