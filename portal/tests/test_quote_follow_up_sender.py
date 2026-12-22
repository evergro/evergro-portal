"""Who signs a quote follow-up (spec 066 Decision 4): the quote's owner, else the agent, else the team."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services.quote_follow_up import get_quote_sender
from portal.tests.utils import make_user

SETTINGS = "Evergro Portal Settings"
STAFF = "sender-staff@example.com"
AGENT = "sender-agent@example.com"
DISABLED = "sender-disabled@example.com"
CUSTOMER = "sender-customer@example.com"
TEAM = {"name": "the Evergro team", "isPerson": False}


def make_staff(email: str, first_name: str, enabled: int = 1) -> None:
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": first_name,
				"user_type": "System User",
				"send_welcome_email": 0,
				"roles": [{"role": "Sales User"}],
			}
		).insert(ignore_permissions=True)
	frappe.db.set_value("User", email, "enabled", enabled)


class TestQuoteSender(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		make_staff(STAFF, "Ntando")
		make_staff(AGENT, "Zodwa")
		make_staff(DISABLED, "Gone", enabled=0)
		make_user(CUSTOMER, "Thandi Customer")
		frappe.db.set_single_value(SETTINGS, "quote_follow_up_agent", None)

	def sender(self, owner: str) -> dict:
		return get_quote_sender(frappe._dict(owner=owner))

	def test_a_quote_made_by_staff_is_signed_by_that_person(self):
		frappe.db.set_single_value(SETTINGS, "quote_follow_up_agent", AGENT)
		self.assertEqual(self.sender(STAFF), {"name": "Ntando", "isPerson": True})

	def test_a_quote_made_by_the_sign_up_flow_or_the_portal_uses_the_agent(self):
		frappe.db.set_single_value(SETTINGS, "quote_follow_up_agent", AGENT)
		self.assertEqual(self.sender("Administrator"), {"name": "Zodwa", "isPerson": True})
		self.assertEqual(self.sender("Guest"), {"name": "Zodwa", "isPerson": True})

	def test_with_no_agent_the_team_signs(self):
		self.assertEqual(self.sender("Administrator"), TEAM)

	def test_a_disabled_or_customer_owner_does_not_sign_and_falls_back(self):
		frappe.db.set_single_value(SETTINGS, "quote_follow_up_agent", AGENT)
		self.assertEqual(self.sender(DISABLED)["name"], "Zodwa")
		self.assertEqual(self.sender(CUSTOMER)["name"], "Zodwa")
		frappe.db.set_single_value(SETTINGS, "quote_follow_up_agent", None)
		self.assertEqual(self.sender(DISABLED), TEAM)
		self.assertEqual(self.sender(CUSTOMER), TEAM)

	def test_a_disabled_agent_falls_back_to_the_team(self):
		frappe.db.set_single_value(SETTINGS, "quote_follow_up_agent", DISABLED)
		self.assertEqual(self.sender("Administrator"), TEAM)

	def test_a_quote_with_no_owner_falls_back(self):
		self.assertEqual(get_quote_sender(frappe._dict()), TEAM)
