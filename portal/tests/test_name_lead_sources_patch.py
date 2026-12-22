"""The patch that names a Campaign as the source of old offer-page leads (spec 062)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.patches import name_lead_sources_after_campaigns as patch
from portal.services import lead_party
from portal.tests.lead_notes import remove_leads
from portal.tests.test_offers import make_campaign

EMAIL = "source-patch-%@example.com"


class TestNameLeadSources(FrappeTestCase):
	def setUp(self):
		remove_leads({"email_id": ["like", EMAIL]})
		self.slug = f"source-patch-{frappe.generate_hash(length=5)}"
		self.campaign = make_campaign(self.slug)
		self.name = frappe.db.get_value("Campaign", {"custom_slug": self.slug})

	def make_old_lead(self, suffix: str, campaign: str | None = None) -> str:
		person = {
			"name": "Old Lead",
			"email": f"source-patch-{suffix}@example.com",
			"phone": "",
			"address": "1 Old Road",
		}
		lead = lead_party.make_lead(person, "Offer page")
		frappe.db.set_value("Lead", lead, {"source": "Offer page", "campaign_name": campaign})
		return lead

	def test_a_lead_takes_its_campaign_from_the_field_or_the_note_and_unknown_ones_stay(self):
		with_field = self.make_old_lead("a", self.name)
		with_note = self.make_old_lead("b")
		lead_party.add_note(with_note, f"Offer: {self.slug}", "<p>x</p>")
		unknown = self.make_old_lead("c")
		patch.execute()
		for lead in (with_field, with_note):
			self.assertEqual(
				frappe.db.get_value("Lead", lead, ["source", "campaign_name"]), (self.name, self.name)
			)
		self.assertEqual(
			frappe.db.get_value("Lead", unknown, ["source", "campaign_name"]), ("Offer page", None)
		)

	def test_a_second_run_changes_nothing(self):
		lead = self.make_old_lead("d", self.name)
		patch.execute()
		modified = frappe.db.get_value("Lead", lead, "modified")
		patch.execute()
		self.assertEqual(frappe.db.get_value("Lead", lead, "modified"), modified)
		self.assertEqual(frappe.db.get_value("Lead", lead, "source"), self.name)
