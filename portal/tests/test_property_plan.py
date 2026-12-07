"""Your price and Start this plan on a customer's property, and the verify ToDo (spec 028 Phase 3)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import portal as portal_api
from portal.services import drawing_check, property_plan
from portal.tests.payment_utils import make_card
from portal.tests.test_offer_subscription import make_priced_property
from portal.tests.test_property_location import PIN
from portal.tests.test_property_quotation import make_staff
from portal.tests.utils import get_type_keys, make_customer_with_login
from portal.tests.visit_utils import make_address

EMAIL = "property-plan@example.com"


def clear_subscriptions(address: str) -> None:
	for subscription in frappe.get_all("Subscription", {"custom_service_address": address}, pluck="name"):
		frappe.db.delete("Service Visit", {"subscription": subscription})
		frappe.delete_doc("Subscription", subscription, force=True)


class TestYourPrice(FrappeTestCase):
	def setUp(self):
		self.customer, self.address = make_priced_property(EMAIL, "50 Price Street")
		clear_subscriptions(self.address)
		frappe.db.delete("Paystack Customer Authorization", {"customer": self.customer})

	def tearDown(self):
		frappe.set_user("Administrator")

	def get(self, address: str | None = None) -> dict:
		frappe.set_user(EMAIL)
		return portal_api.get_property(address or self.address)

	def test_a_verified_property_with_no_plan_has_three_packages(self):
		property_ = self.get()
		offer = property_["offer"]
		self.assertEqual(sorted(offer), sorted(get_type_keys("PropertyOffer")))
		self.assertEqual(len(offer["packages"]), 3)
		self.assertEqual(offer["recommendationId"], "PKG-STANDARD")
		self.assertEqual(len(offer["startDates"]), 4)
		# The clean-up shows with its once-off price for this property (spec 045 Decision 8)
		clean_up = next(add_on for add_on in offer["addOns"] if add_on["id"] == "SRV-CLEANUP")
		self.assertTrue(clean_up["onceOff"])
		self.assertFalse(offer["hasCard"])

	def test_an_unverified_property_shows_no_price(self):
		frappe.db.set_value("Address", self.address, "custom_lawn_verified", 0)
		offer = self.get()["offer"]
		self.assertEqual((offer["isVerified"], offer["packages"]), (False, []))

	def test_another_customers_property_is_refused(self):
		make_customer_with_login("property-plan-other@example.com", "Plan Other")
		frappe.set_user("property-plan-other@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			portal_api.start_property_plan(self.address, "PKG-STANDARD", "Weekly")

	def test_no_card_is_refused_so_the_card_page_opens(self):
		frappe.set_user(EMAIL)
		start = self.get()["offer"]["startDates"][0]
		with self.assertRaises(property_plan.NoSavedCard):
			portal_api.start_property_plan(self.address, "PKG-STANDARD", "Weekly", "[]", start)

	def test_a_start_makes_the_plan_and_a_second_start_is_refused(self):
		make_card(self.customer)
		frappe.db.set_value(
			"Paystack Customer Authorization", {"customer": self.customer}, "recurring_consent", 1
		)
		start = self.get()["offer"]["startDates"][0]
		property_ = portal_api.start_property_plan(
			self.address, "PKG-STANDARD", "Weekly", '["SRV-POOP-SCOOP-ADDON"]', start
		)
		self.assertIsNone(property_["offer"])
		# The customer reads the package and the add-on, not one row for each slice, each named once in plain words
		# with how often beside it (spec 040)
		self.assertEqual(
			[(plan["name"], plan["frequency"]) for plan in property_["plans"]],
			[("Standard Yard Maintenance - Weekly", "Weekly"), ("Weekly Dog Poop Scoop", "Monthly")],
		)
		subscription = frappe.get_doc("Subscription", {"custom_service_address": self.address})
		self.assertEqual((subscription.party, str(subscription.start_date)), (self.customer, start))
		with self.assertRaises(frappe.ValidationError):
			portal_api.start_property_plan(self.address, "PKG-STANDARD", "Weekly", "[]", start)

	def test_a_clean_up_is_a_once_off_order_on_the_first_visit_day(self):
		make_card(self.customer)
		frappe.db.set_value(
			"Paystack Customer Authorization", {"customer": self.customer}, "recurring_consent", 1
		)
		offer = self.get()["offer"]
		start = offer["startDates"][0]
		price = next(add_on for add_on in offer["addOns"] if add_on["id"] == "SRV-CLEANUP")["onceOff"]
		portal_api.start_property_plan(self.address, "PKG-STANDARD", "Weekly", '["SRV-CLEANUP"]', start)
		frappe.set_user("Administrator")
		order = frappe.get_doc("Sales Order", {"customer": self.customer, "docstatus": 1})
		self.assertEqual(str(order.delivery_date), start)
		self.assertEqual([(item.item_code, item.rate) for item in order.items], [("SRV-CLEANUP", price)])

	def test_a_day_that_is_not_offered_is_refused(self):
		make_card(self.customer)
		frappe.db.set_value(
			"Paystack Customer Authorization", {"customer": self.customer}, "recurring_consent", 1
		)
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.ValidationError):
			portal_api.start_property_plan(self.address, "PKG-STANDARD", "Weekly", "[]", "2020-01-01")


class TestDrawingCheck(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("drawing-check@example.com", "Drawing Check")

	def setUp(self):
		self.address = make_address(self.customer, "52 Price Street")
		frappe.db.set_single_value("Evergro Portal Settings", "quote_follow_up_agent", make_staff())

	def tearDown(self):
		frappe.set_user("Administrator")

	def checks(self) -> int:
		return frappe.db.count(
			"ToDo",
			{
				"reference_name": self.address,
				"status": "Open",
				"description": ["like", f"{drawing_check.PREFIX}%"],
			},
		)

	def test_a_customer_drawing_makes_one_open_todo(self):
		frappe.set_user("drawing-check@example.com")
		portal_api.set_property_location(self.address, **PIN)
		portal_api.set_property_location(self.address, **{**PIN, "shapes": PIN["shapes"][:1]})
		self.assertEqual(self.checks(), 1)

	def test_verifying_closes_the_todo(self):
		frappe.set_user("drawing-check@example.com")
		portal_api.set_property_location(self.address, **PIN)
		frappe.set_user("Administrator")
		address = frappe.get_doc("Address", self.address)
		address.custom_lawn_verified = 1
		address.save()
		self.assertEqual(self.checks(), 0)

	def test_a_waitlisted_lead_address_gets_no_todo(self):
		lead = frappe.get_doc(
			{"doctype": "CRM Lead", "first_name": "Wait", "email": "wait-check@example.com"}
		).insert()
		address = frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": "Far away",
				"address_type": "Other",
				"address_line1": "1 Far Away Road",
				"city": "Upington",
				"country": "South Africa",
				"custom_lawn_shapes": frappe.as_json(PIN["shapes"]),
				"links": [{"link_doctype": "CRM Lead", "link_name": lead.name}],
			}
		).insert()
		self.assertFalse(frappe.db.exists("ToDo", {"reference_name": address.name}))
