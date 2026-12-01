"""Offers for existing clients: a popup once for each customer (spec 025)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.api import portal as portal_api
from portal.services import notifications, offers
from portal.tests.test_offers import make_campaign
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address

AUDIENCE = {"custom_audience": "Existing clients"}


class TestMemberOffers(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.email = "member-offer@example.com"
		cls.other_email = "member-offer-other@example.com"
		cls.customer = make_customer_with_login(cls.email, "Member Offer")
		cls.other = make_customer_with_login(cls.other_email, "Member Other")

	def setUp(self):
		frappe.db.delete("Campaign", {"custom_audience": "Existing clients"})
		frappe.db.delete("DefaultValue", {"defkey": ["like", "portal_member_offer_%"]})
		frappe.db.delete("DefaultValue", {"defkey": "portal_home_guide_dismissed"})
		frappe.clear_cache()
		for customer in (self.customer, self.other):
			self.finish_setup(customer)
			notifications.save_settings(customer, "email", {"promotions": True})
		self.campaign = make_campaign(
			None, campaign_name=f"Members {frappe.generate_hash(length=5)}", **AUDIENCE
		)

	def tearDown(self):
		frappe.set_user("Administrator")

	def finish_setup(self, customer):
		"""The guide is open until everything is set up, so these tests dismiss it the way a customer does."""
		email = self.email if customer == self.customer else self.other_email
		frappe.set_user(email)
		portal_api.dismiss_home_guide()
		frappe.set_user("Administrator")

	def offer(self, email=None):
		frappe.set_user(email or self.email)
		return portal_api.get_member_offer()

	def test_an_existing_clients_offer_shows_once_to_a_customer_who_wants_promotions(self):
		self.assertEqual(self.offer()["id"], self.campaign.name)

	def test_a_new_clients_offer_is_never_a_popup(self):
		self.campaign.custom_audience = "New clients"
		self.campaign.save(ignore_permissions=True)
		self.assertIsNone(self.offer())

	def test_a_customer_who_did_not_choose_promotions_sees_nothing(self):
		frappe.set_user(self.other_email)
		notifications.save_settings(self.other, "email", {"promotions": False})
		self.assertIsNone(self.offer(self.other_email))

	def test_dates_are_respected(self):
		self.campaign.custom_end_date = add_days(nowdate(), -1)
		self.campaign.save(ignore_permissions=True)
		self.assertIsNone(self.offer())

	def test_not_now_is_remembered_for_that_person_only(self):
		self.offer()
		portal_api.respond_to_member_offer(self.campaign.name, "dismissed")
		self.assertIsNone(self.offer())
		frappe.clear_cache(user=self.email)
		self.assertIsNone(self.offer())
		self.assertEqual(self.offer(self.other_email)["id"], self.campaign.name)

	def test_accepting_is_remembered_and_makes_a_follow_up(self):
		frappe.db.set_single_value("Evergro Portal Settings", "quote_follow_up_agent", "Administrator")
		self.offer()
		portal_api.respond_to_member_offer(self.campaign.name, "accepted")
		self.assertIsNone(self.offer())
		self.assertTrue(
			frappe.db.exists(
				"ToDo", {"reference_name": self.customer, "description": ["like", "%accepted the offer%"]}
			)
		)

	def test_an_answer_for_an_offer_not_shown_to_the_person_is_refused(self):
		other = make_campaign(
			None,
			campaign_name=f"Hidden {frappe.generate_hash(length=5)}",
			**AUDIENCE,
			custom_end_date=add_days(nowdate(), -1),
		)
		self.offer()
		for campaign, action in (
			(other.name, "accepted"),
			("no-such", "accepted"),
			(self.campaign.name, "delete"),
		):
			with self.assertRaises((frappe.ValidationError, frappe.PermissionError)):
				portal_api.respond_to_member_offer(campaign, action)

	def test_the_guide_goes_first(self):
		frappe.db.delete("DefaultValue", {"defkey": "portal_home_guide_dismissed"})
		frappe.clear_cache()
		self.assertIsNone(self.offer())

	def test_the_public_page_of_a_members_offer_leaks_nothing(self):
		offer = offers.get_offer(self.campaign.custom_slug)
		self.assertEqual(offer, {"slug": self.campaign.custom_slug, "isActive": True, "isMembersOnly": True})
