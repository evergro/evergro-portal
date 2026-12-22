"""One line from the quote to the invoice and the portal, at the same amount to the cent (spec 070 Phase 2)."""

import json
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, flt, nowdate

from portal.services import (
	offer_subscription,
	package_options,
	package_price,
	plan_access,
	plan_change,
	plan_pause,
	plan_upgrade,
	quote_accept,
	quote_choices,
	quote_link,
	quote_print,
	sign_up_payment,
)
from portal.tests.package_utils import (
	FREQUENCIES,
	PACKAGES,
	get_old_lines,
	make_invoice,
	make_plan,
	make_property,
	setup_sold_items,
)
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_offer_subscription import ZONE, make_submitted_quote
from portal.tests.test_property_quotation import set_drawing
from portal.tests.utils import make_user
from portal.tests.visit_utils import make_address

INVITE = "portal.services.quote_accept.invite_to_portal"
SETTINGS = "Evergro Portal Settings"
STANDARD_WEEKLY = "plan:PKG-STANDARD:Weekly"
PREMIUM_WEEKLY = "plan:PKG-PREMIUM:Weekly"


def get_payable(invoice) -> float:
	"""ERPNext rounds an invoice's total to the rand unless the site switches that off."""
	return invoice.rounded_total or invoice.grand_total


def get_option_rows(quotation, option: str) -> list:
	return [row for row in quotation.items if row.custom_choice_group == option]


def accept(name: str, choices: list[str]) -> dict:
	quotation = frappe.get_doc("Quotation", name)
	version = quote_link.offers.get_terms_version(quotation.terms)
	with patch(INVITE, return_value="Invited"):
		return quote_accept.accept_quotation(quotation, "Sipho Dlamini", [], version, "deposit", choices)


def get_prices(customer: str) -> list:
	return frappe.get_all(
		"Item Price",
		filters={"customer": customer},
		fields=["item_code", "custom_property", "price_list_rate"],
		order_by="item_code asc, custom_property asc",
	)


class QuoteCase(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		use_notes_rates()
		setup_sold_items()

	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value(SETTINGS, {"quote_approval_limit": 0, "annual_discount_percent": 10})

	def make_quote(self, label: str, package: str = "PKG-STANDARD"):
		customer, address = make_property(label, "one-line-quote@example.com")
		return customer, address, frappe.get_doc("Quotation", make_submitted_quote(address, package))


class TestTheWholeChain(QuoteCase):
	def test_quoted_accepted_invoiced_and_shown_are_one_amount(self):
		for package in PACKAGES:
			for frequency in FREQUENCIES:
				for interval in ("Month", "Year"):
					with self.subTest(package=package, frequency=frequency, interval=interval):
						self.walk(package, frequency, interval)

	def walk(self, package: str, frequency: str, interval: str):
		customer, address, quotation = self.make_quote(f"Chain {package} {frequency} {interval}")
		option = quote_choices.make_option_id(package, frequency)
		[row] = get_option_rows(quotation, option)
		quoted = flt(row.amount, 2)
		self.assertEqual(
			(row.item_code, row.qty, row.price_list_rate, row.discount_amount or 0),
			(package_options.get_sold_item(package, frequency), 1, row.rate, 0),
		)
		shown = quote_link.serialize_quote(quotation)
		self.assertEqual(next(c["perMonth"] for c in shown["choices"] if c["id"] == option), quoted)
		subscription = self.take(quotation, customer, address, option, interval)
		price = package_price.get(row.item_code, customer, address)
		self.assertEqual(price.price_list_rate, quoted)
		invoice = make_invoice(subscription)
		[line] = invoice.items
		months = 12 if interval == "Year" else 1
		self.assertEqual((line.item_code, line.qty, line.rate), (row.item_code, months, quoted))
		self.assertEqual(invoice.total, flt(quoted * months, 2))
		self.assertEqual(get_payable(invoice), self.get_expected_total(row, months))
		[card] = [c for c in plan_access.get_plans(customer) if c["propertyId"] == address]
		self.assertEqual(card["perMonth"], quoted)

	def take(self, quotation, customer: str, address: str, option: str, interval: str) -> str:
		if interval == "Month":
			accept(quotation.name, [option])
			return frappe.db.get_value("Quotation", quotation.name, "custom_subscription")
		# A year is chosen at sign-up, from the same lines
		lines = [offer_subscription.get_row_line(row) for row in get_option_rows(quotation, option)]
		start = offer_subscription.get_start_dates(address, 1)[0]
		return offer_subscription.make_subscription(customer, address, lines, start, interval="Year")[
			"subscription"
		]

	def get_expected_total(self, row, months: int) -> float:
		"""What the screen shows before paying."""
		lines = [offer_subscription.get_row_line(row)]
		return sign_up_payment.get_invoice_total(lines, [], {}, months)


class TestAccepting(QuoteCase):
	def test_the_second_tap_and_the_second_tab_are_refused(self):
		customer, _address, quotation = self.make_quote("Twice")
		accept(quotation.name, [STANDARD_WEEKLY])
		before = get_prices(customer)
		for choice in (STANDARD_WEEKLY, PREMIUM_WEEKLY):
			with self.assertRaises(quote_accept.QuoteNotAcceptable):
				accept(quotation.name, [choice])
		self.assertEqual(get_prices(customer), before)

	def test_an_expired_quote_writes_no_price(self):
		customer, _address, quotation = self.make_quote("Expired")
		frappe.db.set_value("Quotation", quotation.name, "valid_till", add_days(nowdate(), -1))
		before = get_prices(customer)
		with self.assertRaises(quote_accept.QuoteNotAcceptable):
			accept(quotation.name, [STANDARD_WEEKLY])
		self.assertEqual(get_prices(customer), before)

	def test_a_rate_card_change_after_the_quote_changes_nothing(self):
		customer, address, quotation = self.make_quote("Rate card")
		[row] = get_option_rows(quotation, STANDARD_WEEKLY)
		frappe.db.set_value(
			"Item Price", {"item_code": "SVC-LAWN-SM", "customer": ["is", "not set"]}, "price_list_rate", 9
		)
		accept(quotation.name, [STANDARD_WEEKLY])
		self.assertEqual(package_price.get(row.item_code, customer, address).price_list_rate, row.rate)

	def test_a_start_next_month_bills_the_quoted_price_then(self):
		customer, address, quotation = self.make_quote("Next month")
		[row] = get_option_rows(quotation, STANDARD_WEEKLY)
		lines = [offer_subscription.get_row_line(row)]
		start = add_months(nowdate(), 1)
		name = offer_subscription.make_subscription(customer, address, lines, start)["subscription"]
		invoice = make_invoice(name)
		self.assertEqual(
			(invoice.items[0].rate, get_payable(invoice)), (row.rate, sign_up_payment.get_rounded(row.rate))
		)

	def test_a_start_date_in_the_past_has_a_price_for_its_first_period(self):
		customer, address, quotation = self.make_quote("Past start")
		[row] = get_option_rows(quotation, STANDARD_WEEKLY)
		lines = [offer_subscription.get_row_line(row)]
		start = add_days(nowdate(), -10)
		name = offer_subscription.make_subscription(customer, address, lines, start)["subscription"]
		self.assertEqual(make_invoice(name).items[0].rate, row.rate)

	def test_two_properties_on_one_item_each_keep_their_own_price(self):
		customer, first = make_property("Two homes", "one-line-quote@example.com")
		second = make_address(customer, f"Two homes second {frappe.generate_hash(length=6)}", "Other")
		set_drawing(second, 1800, 150, 80)
		frappe.db.set_value("Address", second, "custom_route_zone", ZONE)
		prices = {}
		for address in (first, second):
			quotation = frappe.get_doc("Quotation", make_submitted_quote(address, "PKG-STANDARD"))
			accept(quotation.name, [STANDARD_WEEKLY])
			[row] = get_option_rows(frappe.get_doc("Quotation", quotation.name), STANDARD_WEEKLY)
			name = frappe.db.get_value("Quotation", quotation.name, "custom_subscription")
			prices[address] = row.rate
			self.assertEqual(make_invoice(name).items[0].rate, row.rate)
		self.assertNotEqual(prices[first], prices[second])
		for address, rate in prices.items():
			price = package_price.get("PKG-YARD-STANDARD-WEEKLY", customer, address)
			self.assertEqual(price.price_list_rate, rate)

	def test_a_sales_user_cannot_edit_a_price(self):
		user = "one-line-sales@example.com"
		if not frappe.db.exists("User", user):
			make_user(user, "One Line Sales")
		frappe.get_doc("User", user).add_roles("Sales User")
		self.assertFalse(frappe.has_permission("Item Price", "write", user=user))
		self.assertFalse(frappe.has_permission("Item Price", "create", user=user))

	def test_an_old_open_quote_still_accepts_in_its_own_shape(self):
		customer, address, quotation = self.make_quote("Old quote")
		old = [
			{**line, "custom_choice_group": STANDARD_WEEKLY, "custom_is_recommended": 1}
			for line in get_old_lines(address, "PKG-STANDARD", "Weekly")
		]
		draft = frappe.copy_doc(quotation)
		draft.docstatus = 0
		draft.set("items", [])
		for line in old:
			draft.append("items", line)
		draft.insert()
		draft.submit()
		accept(draft.name, [STANDARD_WEEKLY])
		subscription = frappe.get_doc(
			"Subscription", frappe.db.get_value("Quotation", draft.name, "custom_subscription")
		)
		self.assertEqual(len(subscription.plans), len(old))
		self.assertFalse(frappe.db.exists("Item Price", {"customer": customer, "custom_property": address}))
		self.assertEqual(make_invoice(subscription.name).total, draft.total)

	def test_a_changed_price_a_quantity_or_a_discount_is_refused_at_submit(self):
		_customer, _address, quotation = self.make_quote("Changed")
		changes = (
			lambda doc: doc.items[0].update({"rate": 1, "price_list_rate": 1}),
			lambda doc: doc.items[0].update({"qty": 2}),
			lambda doc: doc.update({"apply_discount_on": "Grand Total", "discount_amount": 5}),
		)
		for change in changes:
			draft = frappe.copy_doc(quotation)
			draft.docstatus = 0
			change(draft)
			draft.insert()
			with self.assertRaises(frappe.ValidationError):
				draft.submit()

	def test_the_customer_never_sees_how_the_price_was_made(self):
		_customer, _address, quotation = self.make_quote("Private")
		[row] = get_option_rows(quotation, STANDARD_WEEKLY)
		self.assertTrue(row.custom_price_basis)
		shown = json.dumps(
			[quote_link.serialize_quote(quotation), quote_print.get_quote_print_data(quotation)],
			default=str,
		)
		for secret in (row.custom_price_basis, "Rate card", "visit_amount", "referral_base"):
			self.assertNotIn(secret, shown)
		for fieldname in ("custom_price_basis", "custom_price_parts"):
			self.assertTrue(frappe.get_meta("Quotation Item").get_field(fieldname).print_hide)


class TestChangingAPlan(QuoteCase):
	def make_running(self, label: str, interval: str = "Month"):
		customer, address, quotation = self.make_quote(label, "PKG-ESSENTIAL")
		lines = [
			offer_subscription.get_row_line(row)
			for row in get_option_rows(quotation, "plan:PKG-ESSENTIAL:Weekly")
		]
		start = offer_subscription.get_start_dates(address, 1)[0]
		name = offer_subscription.make_subscription(customer, address, lines, start, interval=interval)
		# The first quote is used up, so the upgrade link makes its own
		frappe.db.set_value("Quotation", quotation.name, "custom_subscription", name["subscription"])
		return customer, address, name["subscription"]

	def test_an_upgrade_bills_the_quoted_price_from_the_next_period_only(self):
		for interval in ("Month", "Year"):
			with self.subTest(interval=interval):
				self.check_upgrade(interval)

	def check_upgrade(self, interval: str):
		customer, address, name = self.make_running(f"Upgrade {interval}", interval)
		current = make_invoice(name)
		link = plan_upgrade.get_link(name, customer)
		quotation = frappe.get_doc("Quotation", link["quotation"])
		[row] = get_option_rows(quotation, PREMIUM_WEEKLY)
		accept(quotation.name, [PREMIUM_WEEKLY])
		self.assertEqual(
			frappe.db.get_value("Sales Invoice", current.name, "grand_total"), current.grand_total
		)
		subscription = frappe.get_doc("Subscription", name)
		plan_change.apply_change(subscription)
		subscription.reload()
		invoice = make_invoice(name) if interval == "Month" else None
		self.assertEqual(package_price.get(row.item_code, customer, address).price_list_rate, row.rate)
		self.assertEqual(plan_access.get_monthly_price(subscription), row.rate)
		if invoice:
			self.assertEqual(invoice.items[0].rate, row.rate)

	def test_a_paused_plan_is_not_upgraded_and_its_price_stays(self):
		customer, _address, name = self.make_running("Paused")
		quotation = plan_upgrade.get_link(name, customer)["quotation"]
		before = get_prices(customer)
		with patch.object(plan_pause, "has_pause_ahead", return_value=True):
			with self.assertRaises(plan_upgrade.UpgradeNotAllowed):
				accept(quotation, [PREMIUM_WEEKLY])
		self.assertEqual(get_prices(customer), before)

	def test_a_second_upgrade_while_one_waits_writes_nothing(self):
		customer, _address, name = self.make_running("Pending")
		quotes = [frappe.get_doc("Quotation", plan_upgrade.get_link(name, customer)["quotation"])]
		copy = frappe.copy_doc(quotes[0])
		copy.docstatus = 0
		copy.insert()
		copy.submit()
		accept(quotes[0].name, [PREMIUM_WEEKLY])
		before = get_prices(customer)
		with self.assertRaises(plan_change.ChangeNotAllowed):
			accept(copy.name, [STANDARD_WEEKLY])
		self.assertEqual(get_prices(customer), before)

	def test_an_upgrade_is_dearer_than_what_the_customer_pays_not_the_rate_card(self):
		customer, address, name = self.make_running("Own price")
		item = package_options.get_sold_item("PKG-ESSENTIAL", "Weekly")
		package_price.set_price(item, customer, address, 2400, visit_amount=2400, referral_base=1000)
		now, options = plan_upgrade.get_dearer_options(
			frappe.get_doc("Subscription", name), frappe.get_doc("Address", address)
		)
		self.assertEqual(now, 2400)
		self.assertTrue(all(price > 2400 for _package, _frequency, price in options))


class TestLateFee(QuoteCase):
	def test_the_amended_invoice_keeps_the_line(self):
		from frappe_paystack.utils.late_fee_amendment import amend_with_late_fee

		customer, address = make_property("Late fee", "one-line-quote@example.com")
		item = package_options.get_sold_item("PKG-PREMIUM", "Weekly")
		package_price.set_price(item, customer, address, 2456, visit_amount=1916, referral_base=1300)
		invoice = make_invoice(make_plan(customer, address, [{"item_code": item, "qty": 1}]))
		if invoice.docstatus == 0:
			invoice.submit()
		package_price.set_price(
			item,
			customer,
			address,
			3000,
			visit_amount=2400,
			referral_base=1300,
			valid_from=add_days(nowdate(), 1),
		)
		amended = amend_with_late_fee(invoice, 10)
		line = next(row for row in amended.items if row.item_code == item)
		self.assertEqual(line.rate, 2456)
		self.assertEqual(amended.grand_total, flt(invoice.grand_total * 1.1, 2))
