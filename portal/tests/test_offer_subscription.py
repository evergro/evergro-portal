"""Plans from the price list, Start subscription from a quote, and the follow-up that stops (spec 028 Phase 2)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, nowdate

from portal.api import staff
from portal.services import offer_subscription, route_zones
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_property_quotation import make_staff, set_drawing
from portal.tests.test_route_zones import make_zone
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address

ZONE = "_Test Offer Subscription Zone"


def make_priced_property(email: str, line: str) -> tuple[str, str]:
	use_notes_rates()
	offer_subscription.seed_plans()
	# Made once for each email, so a person never gets a second customer and the session's customer is this one
	customer = frappe.db.get_value("Customer", {"customer_name": f"Customer {line}"})
	customer = customer or make_customer_with_login(email, f"Customer {line}")
	address = frappe.db.get_value("Address", {"address_title": customer, "address_line1": line})
	address = address or make_address(customer, line, "Other")
	set_drawing(address, 700, 150, 80)
	if not frappe.db.exists("Route Zone", ZONE):
		make_zone(ZONE, weekday="Wednesday")
	frappe.db.set_value("Address", address, "custom_route_zone", ZONE)
	return customer, address


def make_submitted_quote(address: str, package: str = "PKG-PREMIUM", add_ons=None, days_ago: int = 0) -> str:
	name = staff.make_quotation(address, package, "Weekly", add_ons or [])
	quotation = frappe.get_doc("Quotation", name)
	quotation.transaction_date = add_days(nowdate(), -days_ago)
	quotation.valid_till = add_days(nowdate(), 30)
	quotation.submit()
	return name


class TestPlanSeed(FrappeTestCase):
	def setUp(self):
		use_notes_rates()

	def test_twice_makes_each_plan_once_priced_from_the_list(self):
		offer_subscription.seed_plans()
		offer_subscription.seed_plans()
		plans = frappe.get_all(
			"Subscription Plan",
			filters={"item": "SVC-LAWN-SM", "billing_interval": "Month"},
			fields=["custom_visits_per_month", "price_determination"],
		)
		self.assertEqual(sorted(plan.custom_visits_per_month for plan in plans), [2, 4])
		self.assertEqual({plan.price_determination for plan in plans}, {"Based On Price List"})
		self.assertEqual(
			frappe.db.count(
				"Subscription Plan",
				{"item": "SVC-GREENCARE-LG", "custom_visits_per_month": 1, "billing_interval": "Month"},
			),
			1,
		)

	def test_an_add_on_with_a_plan_gets_no_second_one(self):
		offer_subscription.seed_plans()
		monthly = {"item": "SRV-PAVE-WEED-ADDON", "billing_interval": "Month"}
		count = frappe.db.count("Subscription Plan", monthly)
		frappe.db.delete("Subscription Plan", {**monthly, "plan_name": ["!=", "_Test Weed Plan"]})
		if not frappe.db.exists("Subscription Plan", "_Test Weed Plan"):
			frappe.get_doc(
				{
					"doctype": "Subscription Plan",
					"plan_name": "_Test Weed Plan",
					"item": "SRV-PAVE-WEED-ADDON",
					"price_determination": "Fixed Rate",
					"cost": 60,
					"currency": "ZAR",
					"billing_interval": "Month",
					"billing_interval_count": 1,
					"custom_visits_per_month": 1,
				}
			).insert()
		offer_subscription.seed_plans()
		self.assertEqual(count, 1)
		self.assertEqual(
			frappe.get_all("Subscription Plan", monthly, pluck="name"),
			["_Test Weed Plan"],
		)

	def test_the_clean_up_has_no_plan(self):
		offer_subscription.seed_plans()
		self.assertFalse(frappe.db.exists("Subscription Plan", {"item": "SRV-CLEANUP"}))


class TestStartSubscription(FrappeTestCase):
	def setUp(self):
		self.customer, self.address = make_priced_property("offer-subscription@example.com", "40 Plan Street")
		for subscription in frappe.get_all(
			"Subscription", {"custom_service_address": self.address}, pluck="name"
		):
			frappe.delete_doc("Subscription", subscription, force=True)
		frappe.set_user(make_staff())

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_one_plan_row_per_quote_line_and_the_first_invoice_is_the_quote_total(self):
		quotation = frappe.get_doc(
			"Quotation", make_submitted_quote(self.address, add_ons=["SRV-POOP-SCOOP-ADDON"])
		)
		result = staff.start_subscription(quotation.name, add_days(nowdate(), 10))
		subscription = frappe.get_doc("Subscription", result["subscription"])
		recommended = [
			item for item in quotation.items if item.custom_is_recommended or not item.custom_choice_group
		]
		self.assertEqual([row.qty for row in subscription.plans], [item.qty for item in recommended])
		subscription.current_invoice_start = subscription.start_date
		items = subscription.get_items_from_plans(subscription.plans)
		self.assertAlmostEqual(sum(item["qty"] * item["rate"] for item in items), quotation.net_total)
		self.assertEqual(
			(subscription.custom_service_address, subscription.custom_create_service_visits),
			(self.address, 1),
		)
		self.assertEqual(
			frappe.db.get_value("Quotation", quotation.name, "custom_subscription"), subscription.name
		)

	def test_a_quote_starts_one_subscription(self):
		quotation = make_submitted_quote(self.address)
		staff.start_subscription(quotation, add_days(nowdate(), 10))
		with self.assertRaises(frappe.ValidationError):
			staff.start_subscription(quotation, add_days(nowdate(), 10))

	def test_a_once_off_add_on_stays_off_the_subscription(self):
		quotation = make_submitted_quote(self.address, add_ons=["SRV-CLEANUP"])
		result = staff.start_subscription(quotation, add_days(nowdate(), 10))
		self.assertEqual(result["onceOff"], ["SRV-CLEANUP"])

	def test_the_start_dates_are_the_zones_open_days_after_the_lead_days(self):
		frappe.db.set_single_value("Evergro Portal Settings", "first_visit_lead_days", 2)
		dates = staff.get_start_dates(make_submitted_quote(self.address))
		self.assertEqual(dates[0], route_zones.get_next_open_day(ZONE, after=add_days(nowdate(), 1)))
		self.assertGreaterEqual(dates[0], getdate(add_days(nowdate(), 2)))
		self.assertEqual([day.strftime("%A") for day in dates], ["Wednesday"] * 4)


class TestFollowUpStops(FrappeTestCase):
	"""Spec 020's Notifications stop once a subscription came from the quote (decisions #58)."""

	def setUp(self):
		self.customer, self.address = make_priced_property("offer-follow-up@example.com", "42 Plan Street")
		for subscription in frappe.get_all(
			"Subscription", {"custom_service_address": self.address}, pluck="name"
		):
			frappe.delete_doc("Subscription", subscription, force=True)

	def test_a_quote_with_a_subscription_is_no_longer_followed_up(self):
		quotation = make_submitted_quote(self.address, days_ago=3)
		notification = frappe.get_doc("Notification", "Quote Follow-up Day 3")
		self.assertIn(quotation, [doc.name for doc in notification.get_documents_for_today()])
		staff.start_subscription(quotation, add_days(nowdate(), 10))
		self.assertNotIn(quotation, [doc.name for doc in notification.get_documents_for_today()])


class TestInvoiceRate(FrappeTestCase):
	"""ERPNext's own reader takes the first Item Price; a price list plan must bill the price valid in the period."""

	def test_a_dated_increase_is_billed_from_its_date(self):
		make_priced_property("offer-invoice-rate@example.com", "44 Plan Street")
		frappe.db.set_value("Item Price", {"item_code": "SVC-LAWN-SM"}, "valid_upto", add_days(nowdate(), 29))
		frappe.get_doc(
			{
				"doctype": "Item Price",
				"item_code": "SVC-LAWN-SM",
				"price_list": "Standard Selling",
				"price_list_rate": 0.9,
				"currency": "ZAR",
				"selling": 1,
				"valid_from": add_days(nowdate(), 30),
			}
		).insert()
		plan = offer_subscription.get_plan("SVC-LAWN-SM", 4)
		subscription = frappe.new_doc("Subscription")
		subscription.plans = []
		subscription.append("plans", {"plan": plan, "qty": 800})
		subscription.current_invoice_start = add_days(nowdate(), 31)
		self.assertAlmostEqual(subscription.get_items_from_plans(subscription.plans)[0]["rate"], 0.9)
		subscription.current_invoice_start = nowdate()
		self.assertAlmostEqual(subscription.get_items_from_plans(subscription.plans)[0]["rate"], 0.8)
