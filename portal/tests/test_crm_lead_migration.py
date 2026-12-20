"""The CRM Lead to ERPNext Lead migration (spec 062, Phase 5): every status, converted leads, waitlist leads with
addresses and notes, one shared email and a second run that changes nothing."""

import unittest

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import crm_lead_migration

PREFIX = "mig-test-"
STATUSES = ["New", "Contacted", "Nurture", "Qualified", "Unqualified", "Junk", "Waitlist", "Converted"]
EXPECTED = {
	"New": "Lead",
	"Contacted": "Open",
	"Nurture": "Interested",
	"Qualified": "Interested",
	"Unqualified": "Do Not Contact",
	"Junk": "Do Not Contact",
	"Waitlist": "Waitlist",
	"Converted": "Converted",
}


def make_crm_leads(count: int = 30) -> list[str]:
	"""CRM Leads that cycle through the statuses. Lead 3 shares the email of lead 2; every eighth lead is converted and
	has a Customer; waitlist leads have an Address and two notes; lead 4 has a code name; lead 5 has no email."""
	names = []
	if not frappe.db.exists("CRM Lead Source", "Offer page"):
		frappe.get_doc({"doctype": "CRM Lead Source", "source_name": "Offer page"}).insert(
			ignore_permissions=True
		)
	for index in range(count):
		status = STATUSES[index % len(STATUSES)]
		fields = {
			"doctype": "CRM Lead",
			"first_name": f"Mig{index}",
			"last_name": "Tester",
			"email": f"{PREFIX}{2 if index == 3 else index}@example.com" if index != 5 else None,
			"mobile_no": f"08255{index:05d}",
			"status": status,
			"source": "Offer page" if status == "Waitlist" else None,
			"converted": int(status == "Converted"),
			"lost_reason": get_lost_reason() if status in ("Unqualified", "Junk") else None,
		}
		name = f"CRM-LD-ZT{index:04d}JO" if index == 4 else None
		lead = frappe.get_doc(fields).insert(ignore_permissions=True, set_name=name)
		names.append(lead.name)
		if status == "Waitlist":
			add_waitlist_records(lead.name, index)
		if status == "Converted":
			add_customer_records(lead.name, index)
	return names


def get_lost_reason() -> str:
	if not frappe.db.exists("CRM Lost Reason", "Migration test"):
		frappe.get_doc({"doctype": "CRM Lost Reason", "lost_reason": "Migration test"}).insert(
			ignore_permissions=True
		)
	return "Migration test"


def add_waitlist_records(lead: str, index: int) -> None:
	make_address(lead, f"{index} Wait Road", "CRM Lead")
	for number in (1, 2):
		frappe.get_doc(
			{
				"doctype": "FCRM Note",
				"title": f"Offer: slug-{number}",
				"content": f"<p>Note {number} of {lead}</p>",
				"reference_doctype": "CRM Lead",
				"reference_docname": lead,
			}
		).insert(ignore_permissions=True)
	frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": "CRM Lead",
			"reference_name": lead,
			"subject": "Area opened sent",
			"content": "Some zone",
		}
	).insert(ignore_permissions=True)


def make_address(lead: str, line: str, link_doctype: str):
	return frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": line,
			"address_type": "Service",
			"address_line1": line,
			"address_line2": "Migville",
			"city": "Johannesburg",
			"pincode": "2196",
			"country": "South Africa",
			"links": [{"link_doctype": link_doctype, "link_name": lead}],
		}
	).insert(ignore_permissions=True)


def add_customer_records(lead: str, index: int) -> None:
	customer = frappe.get_doc(
		{"doctype": "Customer", "customer_name": f"Mig{index} Tester", "customer_group": "Residential"}
	).insert(ignore_permissions=True)
	address = make_address(lead, f"{index} Customer Road", "CRM Lead")
	address.append("links", {"link_doctype": "Customer", "link_name": customer.name})
	address.save(ignore_permissions=True)
	frappe.get_doc(
		{
			"doctype": "Customer Referral",
			"referrer": customer.name,
			"referred_name": f"Mig{index} Friend",
			"crm_lead": lead,
		}
	).insert(ignore_permissions=True)


def count_records() -> dict:
	return {
		"leads": frappe.db.count("Lead"),
		"lead notes": frappe.db.count("CRM Note"),
		"comments": frappe.db.count("Comment", {"reference_doctype": "Lead"}),
		"links": frappe.db.count("Dynamic Link", {"link_doctype": "Lead"}),
		"crm leads": frappe.db.count("CRM Lead"),
		"crm notes": frappe.db.count("FCRM Note"),
	}


@unittest.skipUnless(frappe.db.exists("DocType", "CRM Lead"), "Frappe CRM is not installed")
class TestCrmLeadMigration(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		cls.crm_names = make_crm_leads()
		cls.before = count_records()
		cls.first = crm_lead_migration.migrate()
		cls.after_first = count_records()
		cls.second = crm_lead_migration.migrate()
		cls.after_second = count_records()

	def get_lead(self, crm_name: str):
		return frappe.get_doc("Lead", crm_lead_migration.find_copy(crm_name))

	def test_every_status_maps(self):
		for crm_name in self.crm_names:
			crm_status = frappe.db.get_value("CRM Lead", crm_name, "status")
			self.assertEqual(self.get_lead(crm_name).status, EXPECTED[crm_status], crm_name)

	def test_a_shared_email_makes_one_lead_with_both_names_listed(self):
		second, third = self.crm_names[2], self.crm_names[3]
		self.assertEqual(self.get_lead(second).name, self.get_lead(third).name)
		self.assertGreaterEqual(self.first["merged"], 1)
		self.assertEqual(
			self.first["copied"] + self.first["merged"] + self.first["already_copied"],
			self.first["crm_leads"],
		)

	def test_waitlist_leads_keep_their_notes_comment_and_address_links(self):
		crm_name = self.crm_names[6]
		lead = self.get_lead(crm_name)
		self.assertEqual(len(lead.notes), 2)
		self.assertIn("<strong>Offer: slug-1</strong>", lead.notes[0].note)
		self.assertTrue(
			frappe.db.exists(
				"Comment",
				{"reference_doctype": "Lead", "reference_name": lead.name, "subject": "Area opened sent"},
			)
		)
		address = frappe.db.get_value(
			"Dynamic Link",
			{"parenttype": "Address", "link_doctype": "CRM Lead", "link_name": crm_name},
			"parent",
		)
		self.assertTrue(
			frappe.db.exists(
				"Dynamic Link", {"parent": address, "link_doctype": "Lead", "link_name": lead.name}
			)
		)

	def test_a_converted_lead_links_to_its_customer_and_referral(self):
		crm_name = self.crm_names[7]
		lead = self.get_lead(crm_name)
		customer = frappe.db.get_value("Customer", {"lead_name": lead.name})
		self.assertTrue(customer)
		self.assertEqual(frappe.db.get_value("Customer Referral", {"crm_lead": crm_name}, "lead"), lead.name)

	def test_a_code_name_is_kept(self):
		self.assertEqual(self.get_lead(self.crm_names[4]).name, "LD-ZT0004JO")

	def test_a_lead_without_an_email_is_copied(self):
		self.assertEqual(self.get_lead(self.crm_names[5]).email_id, None)

	def test_the_second_run_changes_nothing(self):
		self.assertEqual(self.after_first, self.after_second)
		self.assertEqual(self.second["copied"], 0)
		self.assertEqual(self.second["merged"], 0)
		self.assertEqual(self.second["already_copied"], self.first["crm_leads"])

	def test_crm_records_are_left_as_they_were(self):
		self.assertEqual(self.before["crm leads"], self.after_second["crm leads"])
		self.assertEqual(self.before["crm notes"], self.after_second["crm notes"])
