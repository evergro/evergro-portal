"""A quote to a Lead makes the Customer when it is accepted, through ERPNext's own conversion (spec 062, Phase 3)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.api import staff
from portal.services import lead_party, offer_subscription, quote_accept, quote_link
from portal.tests.lead_notes import remove_leads
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_offer_subscription import ZONE
from portal.tests.test_property_quotation import make_lead_property, make_staff, set_drawing
from portal.tests.test_quote_follow_up import make_item
from portal.tests.test_quote_link import PAYMENT_LINK, TERMS, checkout, get_key
from portal.tests.test_route_zones import make_zone

EMAIL = "lead-quote-accept@example.com"
SETTINGS = "Evergro Portal Settings"


class LeadQuoteCase(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		remove_leads({"email_id": EMAIL})
		frappe.db.set_single_value(SETTINGS, "quote_deposit_percent", 50)
		frappe.db.set_single_value(SETTINGS, "quote_deposit_threshold", 1000)
		self.address = make_lead_property(EMAIL, "71 Lead Quote Road")
		self.lead = next(
			link.link_name
			for link in frappe.get_doc("Address", self.address).links
			if link.link_doctype == "Lead"
		)

	def tearDown(self):
		frappe.set_user("Administrator")

	def accept(self, quotation):
		data = quote_link.get_shared_quote(quotation.name, get_key(quotation.name))
		frappe.set_user("Guest")
		with (
			patch(PAYMENT_LINK, side_effect=checkout),
			patch("portal.services.quote_accept.invite_to_portal", return_value="Invited"),
		):
			result = quote_accept.accept(
				quotation.name, get_key(quotation.name), "Lindiwe Quote", [], data["termsVersion"]
			)
		frappe.set_user("Administrator")
		return result

	def assert_converted(self) -> str:
		customer = frappe.db.get_value("Customer", {"lead_name": self.lead})
		self.assertTrue(customer, "ERPNext made the Customer from the Lead")
		self.assertEqual(frappe.db.get_value("Lead", self.lead, "status"), "Converted")
		self.assertEqual(frappe.db.get_value("Customer", customer, "customer_group"), "Residential")
		address = frappe.get_doc("Address", self.address)
		self.assertIn(customer, [link.link_name for link in address.links if link.link_doctype == "Customer"])
		contact = frappe.db.get_value("Contact Email", {"email_id": EMAIL}, "parent")
		self.assertTrue(
			frappe.db.exists(
				"Dynamic Link", {"parent": contact, "link_doctype": "Customer", "link_name": customer}
			)
		)
		return customer


class TestOnceOffQuoteToLead(LeadQuoteCase):
	def make_quote(self):
		return (
			frappe.get_doc(
				{
					"doctype": "Quotation",
					"quotation_to": "Lead",
					"party_name": self.lead,
					"company": frappe.db.get_single_value("Global Defaults", "default_company"),
					"transaction_date": nowdate(),
					"valid_till": add_days(nowdate(), 30),
					"terms": TERMS,
					"shipping_address_name": self.address,
					"items": [
						{"item_code": make_item(), "qty": 1, "rate": 1200, "description": "Clear the garden"}
					],
				}
			)
			.insert(ignore_permissions=True)
			.submit()
		)

	def test_accepting_makes_the_customer_and_the_order(self):
		quotation = self.make_quote()
		self.accept(quotation)
		customer = self.assert_converted()
		self.assertTrue(
			frappe.db.exists("Sales Order", {"customer": customer, "docstatus": 1, "grand_total": 1200})
		)
		self.assertEqual(frappe.db.get_value("Quotation", quotation.name, "quotation_to"), "Customer")


class TestMaintenanceQuoteToLead(LeadQuoteCase):
	def test_a_staff_quote_to_the_lead_starts_a_subscription_for_the_new_customer(self):
		use_notes_rates()
		offer_subscription.seed_plans()
		set_drawing(self.address, 700, 150, 80)
		if not frappe.db.exists("Route Zone", ZONE):
			make_zone(ZONE, weekday="Wednesday")
		frappe.db.set_value("Address", self.address, "custom_route_zone", ZONE)
		frappe.set_user(make_staff())
		name = staff.make_quotation(self.address, "PKG-PREMIUM", "Weekly", [])
		frappe.set_user("Administrator")
		quotation = frappe.get_doc("Quotation", name)
		self.assertEqual((quotation.quotation_to, quotation.party_name), ("Lead", self.lead))
		# The quote email goes to the lead's address, which ERPNext copies to the quote
		self.assertEqual(quotation.contact_email, EMAIL)
		quotation.valid_till = add_days(nowdate(), 30)
		quotation.submit()
		result = self.accept(quotation)
		self.assertEqual(result["next"], "invite")
		customer = self.assert_converted()
		self.assertEqual(
			frappe.db.get_value("Subscription", result_subscription(quotation.name), "party"), customer
		)
		# The price follows the property to the new customer
		[row] = [row for row in frappe.get_doc("Quotation", quotation.name).items if row.custom_price_parts]
		price = {"customer": customer, "custom_property": self.address, "item_code": row.item_code}
		self.assertEqual(frappe.db.get_value("Item Price", price, "price_list_rate"), row.rate)


def result_subscription(quotation: str) -> str:
	return frappe.db.get_value("Quotation", quotation, "custom_subscription")


class TestLeadParty(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		remove_leads({"email_id": ["like", "lead-party-%@example.com"]})
		self.person = {
			"name": "Zodwa Party",
			"email": "lead-party-one@example.com",
			"phone": "0825550999",
			"address": "9 Party Road",
			"suburb": "Rosebank",
			"city": "Johannesburg",
		}

	def test_the_same_phone_or_email_finds_the_lead_not_a_second_one(self):
		lead = lead_party.get_or_make_lead(self.person, "Offer page")
		by_email = {**self.person, "phone": "0825550998"}
		by_phone = {**self.person, "email": "lead-party-two@example.com"}
		self.assertEqual(lead_party.get_or_make_lead(by_email, "Offer page"), lead)
		self.assertEqual(lead_party.get_or_make_lead(by_phone, "Offer page"), lead)
		self.assertEqual(frappe.db.get_value("Lead", lead, "source"), "Offer page")

	def test_a_phone_is_found_in_the_local_and_the_international_form(self):
		lead = lead_party.make_lead(self.person, "Offer page")
		frappe.db.set_value("Lead", lead, "mobile_no", "+27825550999")
		for phone in ("0825550999", "+27 82 555 0999", "27825550999"):
			moved = {**self.person, "phone": phone, "email": "lead-party-new@example.com"}
			self.assertEqual(lead_party.find_lead(moved), lead, phone)
		self.assertEqual(frappe.db.count("Lead", {"mobile_no": ["like", "%825550999"]}), 1)

	def test_a_lead_from_a_campaign_takes_the_campaign_as_its_source(self):
		lead = lead_party.make_lead(self.person, "Offer page", "Refer a friend")
		self.assertEqual(
			frappe.db.get_value("Lead", lead, ["source", "campaign_name"]),
			("Refer a friend", "Refer a friend"),
		)
		self.assertTrue(frappe.db.exists("Lead Source", "Refer a friend"))

	def test_a_lead_with_no_campaign_keeps_the_given_source(self):
		lead = lead_party.make_lead(self.person, "Website contact form")
		self.assertEqual(
			frappe.db.get_value("Lead", lead, ["source", "campaign_name"]), ("Website contact form", None)
		)

	def test_a_note_opens_with_its_title_and_stays_in_order(self):
		lead = lead_party.make_lead(self.person, "Referral")
		lead_party.add_note(lead, "Offer: spring", "<p>One</p>")
		lead_party.add_note(lead, "Terms accepted: 2", "<p>Two</p>")
		notes = [row.note for row in frappe.get_doc("Lead", lead).notes]
		self.assertEqual(notes[0], "<p><strong>Offer: spring</strong></p><p>One</p>")
		self.assertIn("Terms accepted: 2", notes[1])

	def test_the_waitlist_takes_a_new_lead_but_not_an_ongoing_one(self):
		lead = lead_party.make_lead(self.person, "Offer page")
		self.assertTrue(lead_party.set_waitlist_status(lead))
		self.assertFalse(lead_party.set_waitlist_status(lead))
		frappe.db.set_value("Lead", lead, "status", "Replied")
		self.assertFalse(lead_party.set_waitlist_status(lead))
		self.assertEqual(frappe.db.get_value("Lead", lead, "status"), "Replied")

	def test_a_new_lead_gets_the_code_name(self):
		lead = lead_party.make_lead(self.person, "Offer page")
		self.assertRegex(lead, r"^LD-ZP0009JO\d*$|^LD-ZP\d{4}JO$")
