"""Make customer and Make quotation from a verified Address (spec 028 Phase 1)."""

import random

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import staff
from portal.services import offer_catalogue, property_quotation
from portal.tests.lead_notes import remove_leads
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.utils import make_customer_with_login, make_user
from portal.tests.visit_utils import make_address

STAFF = "quote-staff@example.com"


def make_staff() -> str:
	if not frappe.db.exists("User", STAFF):
		make_user(STAFF, "Quote Staff")
		frappe.db.set_value("User", STAFF, "user_type", "System User")
	user = frappe.get_doc("User", STAFF)
	user.add_roles("Sales User", "Sales Manager", "Accounts User")
	return STAFF


def set_drawing(address: str, lawn: float, paving: float = 0, beds: float = 0, verified: int = 1) -> None:
	"""The areas the server works out from the shapes, set directly: the tests are about prices, not shapes."""
	frappe.db.set_value(
		"Address",
		address,
		{
			"custom_lawn_area": lawn,
			"custom_paving_area": paving,
			"custom_beds_area": beds,
			"custom_lawn_verified": verified,
		},
	)


def make_lead_property(email: str, line: str) -> str:
	# ERPNext allows one Lead for an email, and each Lead made a Contact with it
	remove_leads({"email_id": email})
	frappe.db.delete("Contact Email", {"email_id": email})
	lead = frappe.get_doc(
		{
			"doctype": "Lead",
			"first_name": "Lindiwe",
			"last_name": "Quote",
			"email_id": email,
			# A number no seeded Contact has: a lead is matched to a Contact by phone as well as by email
			"mobile_no": f"07{random.randint(10**7, 10**8 - 1)}",
		}
	).insert(ignore_permissions=True)
	address = frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": line,
			"address_type": "Other",
			"address_line1": line,
			"city": "Pretoria",
			"country": "South Africa",
			"links": [{"link_doctype": "Lead", "link_name": lead.name}],
		}
	).insert(ignore_permissions=True)
	return address.name


class TestQuoteLines(FrappeTestCase):
	def setUp(self):
		use_notes_rates()
		self.customer = make_customer_with_login("quote-lines@example.com", "Quote Lines Customer")
		self.address = make_address(self.customer, "12 Quote Street", "Other")
		set_drawing(self.address, 700, 150, 80)

	def lines(self, package: str, frequency: str = "Weekly", add_ons=None, address=None) -> list[dict]:
		doc = frappe.get_doc("Address", address or self.address)
		return property_quotation.get_lines(doc, package, frequency, add_ons or [])

	def test_premium_weekly_has_the_package_slices_greencare_and_the_add_ons(self):
		lines = self.lines("PKG-PREMIUM", add_ons=["SRV-POOP-SCOOP-ADDON", "SRV-CLEANUP"])
		quantities = {line["item_code"]: (line["qty"], line["rate"]) for line in lines}
		self.assertEqual(lines[0]["item_code"], "PKG-PREMIUM")
		self.assertEqual(lines[0]["rate"], 0)
		self.assertEqual(quantities["SVC-LAWN-SM"], (800, 0.8))
		self.assertEqual(quantities["SVC-LAWN-MED"], (1600, 0.55))
		self.assertEqual(quantities["SVC-LAWN-LG"], (400, 0.4))
		self.assertEqual(quantities["SVC-PAVE"], (600, 0.1))
		self.assertEqual(quantities["SVC-BEDS"], (320, 0.55))
		self.assertEqual(quantities["SVC-GREENCARE-LG"], (1, 540))
		self.assertEqual(quantities["SRV-POOP-SCOOP-ADDON"], (1, 250))
		self.assertIn(
			"once-off", next(line for line in lines if line["item_code"] == "SRV-CLEANUP")["description"]
		)
		self.assertNotIn(offer_catalogue.CALL_OUT_ITEM, quantities)
		package_lines = [line for line in lines if not line["item_code"].startswith("SRV-")]
		self.assertAlmostEqual(sum(line["qty"] * line["rate"] for line in package_lines), 2456)

	def test_a_small_lawn_gets_the_call_out_top_up_in_cents(self):
		set_drawing(self.address, 100)
		lines = self.lines("PKG-ESSENTIAL")
		quantities = {line["item_code"]: (line["qty"], line["rate"]) for line in lines}
		self.assertEqual(quantities["SVC-LAWN-SM"], (400, 0.8))
		self.assertEqual(quantities[offer_catalogue.CALL_OUT_ITEM], (17000 * 4, 0.01))
		self.assertAlmostEqual(sum(line["qty"] * line["rate"] for line in lines), 1000)

	def test_fortnightly_counts_two_visits(self):
		quantities = {line["item_code"]: line["qty"] for line in self.lines("PKG-ESSENTIAL", "Fortnightly")}
		self.assertEqual(quantities["SVC-LAWN-SM"], 400)

	def test_an_unverified_property_is_not_priced(self):
		set_drawing(self.address, 700, verified=0)
		with self.assertRaises(property_quotation.PropertyNotPriced):
			self.lines("PKG-ESSENTIAL")

	def test_an_add_on_without_a_price_is_refused(self):
		with self.assertRaises(property_quotation.PropertyNotPriced):
			self.lines("PKG-ESSENTIAL", add_ons=["SVC-EDGE"])


class TestMakeQuotation(FrappeTestCase):
	def setUp(self):
		use_notes_rates()
		self.customer = make_customer_with_login("quote-make@example.com", "Quote Make Customer")
		self.address = make_address(self.customer, "14 Quote Street", "Other")
		set_drawing(self.address, 700, 150, 80)
		frappe.set_user(make_staff())

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_the_quotation_is_a_draft_on_standard_selling_for_the_property(self):
		name = staff.make_quotation(self.address, "PKG-PREMIUM", "Weekly", '["SRV-POOP-SCOOP-ADDON"]')
		quotation = frappe.get_doc("Quotation", name)
		self.assertEqual(
			(
				quotation.docstatus,
				quotation.party_name,
				quotation.selling_price_list,
				quotation.shipping_address_name,
			),
			(0, self.customer, "Standard Selling", self.address),
		)
		recommended = [row for row in quotation.items if row.custom_is_recommended]
		self.assertEqual(recommended[0].item_code, "PKG-PREMIUM")
		self.assertEqual(recommended[1].uom, "Square Meter")
		self.assertAlmostEqual(quotation.net_total, 2456 + 250)

	def test_an_unverified_address_is_refused(self):
		set_drawing(self.address, 700, verified=0)
		with self.assertRaises(property_quotation.PropertyNotPriced):
			staff.make_quotation(self.address, "PKG-ESSENTIAL", "Weekly")

	def test_a_customer_cannot_price_a_property(self):
		frappe.set_user("quote-make@example.com")
		with self.assertRaises(frappe.PermissionError):
			staff.get_property_prices(self.address)

	def test_the_prices_recommend_the_package_the_drawing_needs(self):
		prices = staff.get_property_prices(self.address, "Weekly")
		self.assertEqual(prices["recommendationId"], "PKG-STANDARD")
		self.assertEqual(len(prices["packages"]), 3)


class TestMakeCustomerFromLead(FrappeTestCase):
	def setUp(self):
		use_notes_rates()
		frappe.db.delete("Contact Email", {"email_id": "lead-quote@example.com"})
		self.address = make_lead_property("lead-quote@example.com", "33 Lead Road")
		set_drawing(self.address, 300)
		frappe.set_user(make_staff())

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_the_customer_is_linked_to_the_address_and_contact_and_the_lead_is_converted(self):
		customer = staff.make_customer_from_lead(self.address)
		address = frappe.get_doc("Address", self.address)
		lead = next(link.link_name for link in address.links if link.link_doctype == "Lead")
		self.assertIn(customer, [link.link_name for link in address.links if link.link_doctype == "Customer"])
		self.assertEqual(frappe.db.get_value("Lead", lead, "status"), "Converted")
		contact = frappe.db.get_value("Contact Email", {"email_id": "lead-quote@example.com"}, "parent")
		self.assertTrue(
			frappe.db.exists(
				"Dynamic Link", {"parent": contact, "link_doctype": "Customer", "link_name": customer}
			)
		)
		self.assertEqual(frappe.db.get_value("Customer", customer, "customer_group"), "Residential")

	def test_twice_makes_one_customer(self):
		first = staff.make_customer_from_lead(self.address)
		second = staff.make_customer_from_lead(self.address)
		self.assertEqual(first, second)
		links = frappe.get_all(
			"Dynamic Link", filters={"parent": self.address, "link_doctype": "Customer"}, pluck="link_name"
		)
		self.assertEqual(links, [first])

	def test_an_unverified_lead_property_is_refused(self):
		set_drawing(self.address, 300, verified=0)
		with self.assertRaises(property_quotation.PropertyNotPriced):
			staff.make_customer_from_lead(self.address)
