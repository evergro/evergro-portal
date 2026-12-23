"""A price increase: the preview, the dated prices, the notice and taking it back (spec 070 Phase 6)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, flt, getdate, nowdate

from portal.services import (
	area_rates,
	minimum_visit_seed,
	offer_subscription,
	package_price,
	price_increase,
	price_notice,
	pricing,
	rate_card,
)
from portal.tests.package_utils import make_invoice, make_old_plan, make_property, setup_sold_items
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_property_quotation import set_drawing

SETTINGS = "Evergro Portal Settings"
ITEM = "PKG-YARD-STANDARD-WEEKLY"
ESSENTIAL = "PKG-YARD-ESSENTIAL-WEEKLY"
ADD_ON = "SRV-POOP-SCOOP-ADDON"
EMAIL = "price-increase@example.com"


class IncreaseCase(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		use_notes_rates()
		setup_sold_items()
		minimum_visit_seed.seed()

	def setUp(self):
		frappe.set_user("Administrator")
		# An increase changes everybody's prices, so each test takes its own back
		frappe.db.savepoint("increase")
		self.addCleanup(frappe.db.rollback, save_point="increase")
		frappe.db.set_single_value(SETTINGS, "price_increase_notice_days", 30)
		self.day = add_days(nowdate(), 40)
		self.mine = []
		# Only this test's plans, whatever the site holds
		plans = patch.object(
			rate_card,
			"get_running_plans",
			side_effect=lambda: [frappe.get_doc("Subscription", name) for name in self.mine],
		)
		self.enterContext(plans)

	def make_plan(self, item: str = ITEM, reason: str = "", add_on: bool = False, interval="Month", **price):
		"""A plan at the rate card's price of today, or at `rate` by hand."""
		customer, address = make_property(f"Increase {frappe.generate_hash(length=6)}", EMAIL)
		rate = price.get("rate") or rate_card.get_rate(address, item)
		package_price.set_price(
			item, customer, address, rate, visit_amount=rate, referral_base=rate, reason=reason
		)
		lines = [{"item_code": item, "qty": 1}]
		if add_on:
			lines.append({"item_code": ADD_ON, "qty": 1})
		start = offer_subscription.get_start_dates(address, 1)[0]
		name = offer_subscription.make_subscription(customer, address, lines, start, interval=interval)
		self.mine.append(name["subscription"])
		return name["subscription"]

	def make_increase(self, percent: float = 8, **values):
		doc = {"doctype": "Price Increase", "percent": percent, "effective_date": self.day, **values}
		return frappe.get_doc(doc).insert()

	def get_row(self, doc, name: str, table: str = "customers"):
		return next(row for row in doc.get(table) if row.subscription == name)

	def bill(self, name: str, start) -> float:
		"""What the period that starts on the day bills."""
		end = add_days(add_months(getdate(start), 1), -1)
		frappe.db.set_value(
			"Subscription", name, {"current_invoice_start": start, "current_invoice_end": end}
		)
		return make_invoice(name).items[0].rate


class TestPreview(IncreaseCase):
	def test_eight_percent_for_everyone(self):
		name = self.make_plan()
		doc = self.make_increase()
		row = self.get_row(doc, name)
		self.assertAlmostEqual(row.percent, 8, delta=1)
		self.assertEqual((doc.old_total, doc.new_total), (row.old_month, row.new_month))
		self.assertEqual((doc.customer_count, row.is_flagged), (1, 0))
		rates = {rate.item: (rate.old_rate, rate.new_rate) for rate in doc.rates}
		self.assertEqual(rates["SVC-LAWN-SM"], (0.8, 0.86))
		self.assertEqual(rates["RULE-MIN-VISIT-WEEKLY"], (250, 270))
		# Nothing is written yet
		self.assertEqual(pricing.get_selling_rate("SVC-LAWN-SM", self.day), 0.8)

	def test_the_scope_is_empty_until_staff_fill_it(self):
		"""Frappe fills some fields from the site's defaults, which would quietly raise only one group."""
		frappe.db.set_default("customer_group", frappe.db.get_value("Customer Group", {"is_group": 0}))
		self.assertTrue(price_increase.is_for_everyone(self.make_increase()))

	def test_a_date_inside_the_notice_days_is_refused(self):
		self.day = add_days(nowdate(), 29)
		with self.assertRaises(frappe.ValidationError):
			self.make_increase()
		self.day = add_days(nowdate(), 30)
		self.make_increase()

	def test_a_hand_price_stays_unless_ticked(self):
		name = self.make_plan(rate=1000, reason="Agreed")
		row = self.get_row(self.make_increase(), name, "not_changed")
		self.assertIn("Agreed", row.note)
		doc = self.make_increase(raise_custom_prices=1)
		self.assertEqual(self.get_row(doc, name).new_price, 1080)
		doc.submit()
		price = frappe.get_doc("Item Price", self.get_row(doc, name).item_price)
		self.assertEqual((price.custom_price_source, price.custom_reason), ("Custom", "Agreed"))

	def test_a_redrawn_lawn_is_flagged(self):
		name = self.make_plan()
		address = frappe.db.get_value("Subscription", name, "custom_service_address")
		set_drawing(address, 1100, 150, 80)
		self.assertTrue(self.get_row(self.make_increase(), name).is_flagged)

	def test_add_ons_rise_for_everyone_and_are_in_the_month(self):
		name = self.make_plan(rate=1000, reason="Agreed", add_on=True)
		add_on = pricing.get_selling_rate(ADD_ON)
		row = self.get_row(self.make_increase(), name)
		self.assertEqual((row.old_price, row.new_price), (1000, 1000))
		self.assertEqual(flt(row.new_month - row.old_month, 2), flt(flt(add_on * 1.08, 2) - add_on, 2))
		without = self.make_increase(include_add_ons=0)
		self.assertTrue(self.get_row(without, name, "not_changed"))

	def test_a_price_in_a_unit_the_item_does_not_list_still_rises(self):
		"""Production's pavement weed control: sold by the month, priced per m², without m² among its units."""
		item = "SRV-PAVE-WEED-ADDON"
		frappe.db.delete("Item Price", {"item_code": item})
		row = {"doctype": "Item Price", "item_code": item, "price_list": pricing.PRICE_LIST, "uom": "Nos"}
		price = frappe.get_doc({**row, "price_list_rate": 1, "valid_from": "2026-01-01"})
		price.db_insert()
		price.db_set({"uom": pricing.SQUARE_METRE, "price_list_rate": 0.5, "selling": 1})
		frappe.db.delete("UOM Conversion Detail", {"parent": item, "uom": pricing.SQUARE_METRE})
		doc = self.make_increase(percent=10)
		doc.submit()
		self.assertEqual(pricing.get_selling_rate(item, self.day, uom=pricing.SQUARE_METRE), 0.55)

	def test_a_plan_of_several_rows_is_flagged_when_it_rises_unevenly(self):
		"""Its call-out top-up is in cents, which no percent changes."""
		customer, address = make_property(f"Increase {frappe.generate_hash(length=6)}", EMAIL)
		set_drawing(address, 200, 0, 0)
		name = make_old_plan(customer, address, "PKG-STANDARD", "Weekly")
		self.mine.append(name)
		row = self.get_row(self.make_increase(), name)
		self.assertLess(row.percent, 7)
		self.assertTrue(row.is_flagged)

	def test_the_reasons_a_plan_is_left(self):
		ending, waiting, undrawn = self.make_plan(), self.make_plan(), self.make_plan()
		frappe.db.set_value("Subscription", ending, "cancel_at_period_end", 1)
		frappe.db.set_value("Subscription", waiting, "custom_pending_change", "[]")
		set_drawing(frappe.db.get_value("Subscription", undrawn, "custom_service_address"), 700, verified=0)
		doc = self.make_increase()
		for name, note in ((ending, "ending"), (waiting, "waiting"), (undrawn, "drawing")):
			self.assertIn(note, self.get_row(doc, name, "not_changed").note)


class TestSubmit(IncreaseCase):
	def test_the_period_before_the_date_keeps_the_old_price(self):
		name = self.make_plan()
		old = rate_card.get_price(frappe.get_doc("Subscription", name), ITEM).price_list_rate
		doc = self.make_increase()
		doc.submit()
		new = self.get_row(doc, name).new_price
		self.assertGreater(new, old)
		self.assertEqual(self.bill(name, add_days(self.day, -1)), old)
		self.assertEqual(self.bill(name, self.day), new)

	def test_the_new_card_prices_the_plan_the_same(self):
		name = self.make_plan()
		doc = self.make_increase()
		doc.submit()
		address = frappe.db.get_value("Subscription", name, "custom_service_address")
		card = area_rates.get_card(self.day)
		self.assertEqual(rate_card.get_rate(address, ITEM, card), self.get_row(doc, name).new_price)
		self.assertEqual(card["minimums"]["Weekly"], 270)
		self.assertEqual(area_rates.get_card()["minimums"]["Weekly"], 250)

	def test_a_yearly_plan_keeps_its_price_until_it_renews(self):
		name = self.make_plan(interval="Year")
		doc = self.make_increase()
		doc.submit()
		row = self.get_row(doc, name)
		start = frappe.db.get_value("Subscription", name, "current_invoice_start")
		self.assertEqual(make_invoice(name).items[0].rate, row.old_price)
		subscription = frappe.get_doc("Subscription", name)
		subscription.current_invoice_start = add_months(getdate(start), 12)
		renewed = subscription.get_items_from_plans(subscription.plans)
		self.assertEqual(renewed[0]["rate"], row.new_price)

	def test_an_unticked_customer_keeps_the_price(self):
		name, other = self.make_plan(), self.make_plan()
		doc = self.make_increase()
		self.get_row(doc, name).is_included = 0
		doc.save()
		doc.submit()
		row = self.get_row(doc, name, "customers")
		self.assertEqual((row.new_price, row.item_price), (row.old_price, None))
		self.assertTrue(self.get_row(doc, other).item_price)

	def test_a_scope_raises_only_those_and_leaves_the_card(self):
		standard, essential = self.make_plan(), self.make_plan(ESSENTIAL)
		doc = self.make_increase(item=ITEM)
		doc.submit()
		self.assertEqual([row.subscription for row in doc.customers], [standard])
		self.assertEqual(doc.rates, [])
		self.assertEqual(pricing.get_selling_rate("SVC-LAWN-SM", self.day), 0.8)
		self.assertNotIn(essential, [row.subscription for row in doc.not_changed])

	def test_a_change_after_the_preview_stops_it(self):
		name = self.make_plan()
		doc = self.make_increase()
		address = frappe.db.get_value("Subscription", name, "custom_service_address")
		set_drawing(address, 1100, 150, 80)
		with self.assertRaisesRegex(frappe.ValidationError, "since the preview"):
			doc.submit()

	def test_a_second_one_from_the_same_day_is_refused(self):
		self.make_plan()
		self.make_increase().submit()
		with self.assertRaisesRegex(frappe.ValidationError, "already has a price"):
			self.make_increase().submit()


class TestUndo(IncreaseCase):
	def count_prices(self) -> int:
		return frappe.db.count("Item Price")

	def test_cancelling_before_the_date_takes_back_exactly_its_prices(self):
		name = self.make_plan()
		before = self.count_prices()
		doc = self.make_increase()
		doc.submit()
		self.assertGreater(self.count_prices(), before)
		doc.cancel()
		self.assertEqual(self.count_prices(), before)
		self.assertEqual(self.bill(name, self.day), doc.customers[0].old_price)

	def test_a_price_an_invoice_used_stays(self):
		name = self.make_plan()
		doc = self.make_increase()
		doc.submit()
		invoice_price = self.bill(name, self.day)
		price = self.get_row(doc, name).item_price
		doc.reload()
		doc.cancel()
		self.assertEqual(frappe.db.get_value("Item Price", price, "price_list_rate"), invoice_price)

	def test_after_the_date_it_is_refused(self):
		self.make_plan()
		doc = self.make_increase()
		doc.submit()
		frappe.db.set_value("Price Increase", doc.name, "effective_date", nowdate())
		doc.reload()
		with self.assertRaisesRegex(frappe.ValidationError, "negative percent"):
			doc.cancel()


class TestNotice(IncreaseCase):
	def test_it_says_both_prices_and_the_invoice_day_once(self):
		name = self.make_plan()
		doc = self.make_increase()
		self.assertRaises(frappe.ValidationError, price_notice.send, doc)
		doc.submit()
		logs = {"type": "Price Change", "for_user": EMAIL}
		before = frappe.db.count("Notification Log", logs)
		self.assertEqual(len(doc.send_notice()["told"]), 1)
		doc.reload()
		self.assertEqual(doc.send_notice()["told"], [])
		self.assertEqual(frappe.db.count("Notification Log", logs), before + 1)
		text = frappe.get_last_doc("Notification Log", logs).email_content
		row = self.get_row(doc, name)
		for amount in (row.old_month, row.new_month):
			self.assertIn(price_notice.plan_access.get_money_text(amount), text)
		first = price_notice.get_first_day(frappe.get_doc("Subscription", name), self.day)
		self.assertGreaterEqual(first, getdate(self.day))
		self.assertIn(frappe.utils.formatdate(first, "d MMMM yyyy"), text)
		self.assertTrue(doc.notice_sent_on)

	def test_a_customer_without_a_login_is_named(self):
		name = self.make_plan()
		customer = frappe.db.get_value("Subscription", name, "party")
		frappe.db.delete("Portal User", {"parent": customer})
		doc = self.make_increase()
		doc.submit()
		self.assertEqual(len(doc.get_notice()["without_login"]), 1)
		self.assertEqual(len(doc.send_notice()["not_told"]), 1)


class TestLateBuyers(IncreaseCase):
	def test_who_buys_after_the_submit_is_listed_once(self):
		plans = [self.make_plan(), self.make_plan(), self.make_plan(rate=900, reason="Agreed")]
		late = plans[1]
		# The increase is made before the last two bought: a plan at today's card is what a late sale is
		self.mine = plans[:1]
		doc = self.make_increase()
		doc.submit()
		self.assertEqual(price_notice.get_late_buyers(doc), [])
		self.mine = plans
		self.assertEqual(price_notice.get_late_buyers(doc), [late])
		price_notice.list_late_buyers()
		price_notice.list_late_buyers()
		todos = frappe.get_all("ToDo", {"reference_name": doc.name}, pluck="description")
		self.assertEqual(len(todos), 1)
		self.assertIn(late, todos[0])
