"""A friend opens a customer's referral link and signs up through the offer flow (spec 032 Phase 2)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate

from portal.services import offer_quote, offers, referral_signup, referrals
from portal.tests.test_offer_api import OUTSIDE
from portal.tests.test_offer_flow import make_question
from portal.tests.test_offer_sign_up import EMAIL, PHONE, SignUpCase
from portal.tests.utils import make_customer_with_login

REFERRER_EMAIL = "referral-sign-up-owner@example.com"
FIELD = "custom_first_invoice_discount_percent"


class ReferralCase(SignUpCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		self.referrer = frappe.db.get_value("Portal User", {"user": REFERRER_EMAIL}, "parent")
		if not self.referrer:
			self.referrer = make_customer_with_login(REFERRER_EMAIL, "Lindiwe Referrer")
		frappe.db.set_value("User", REFERRER_EMAIL, "mobile_no", None)
		frappe.db.delete("Customer Referral", {"referrer": self.referrer})
		self.code = referrals.get_or_create_code(self.referrer)
		self.campaign = frappe.db.get_value("Campaign", {"custom_slug": self.slug})
		frappe.db.set_value(
			"Campaign",
			self.campaign,
			{
				"custom_reward_type": offers.REFERRAL_DISCOUNT,
				"custom_referral_percent": 15,
				"custom_start_date": nowdate(),
			},
		)
		frappe.set_user("Guest")

	def selection(self, **changes):
		return super().selection(**{"ref": self.code, **changes})

	def referral(self) -> dict | None:
		return frappe.db.get_value(
			"Customer Referral",
			{"referrer": self.referrer},
			["status", "referred_customer", "crm_lead", "campaign", "referred_name"],
			as_dict=True,
		)


class TestTheLink(ReferralCase):
	def test_a_code_opens_the_newest_running_referral_offer_with_the_code(self):
		self.assertEqual(
			referral_signup.get_referral_redirect(self.code), f"/offer/{self.slug}?ref={self.code}"
		)

	def test_an_unknown_code_goes_to_the_same_offer_and_names_nobody(self):
		self.assertEqual(
			referral_signup.get_referral_redirect("NOBODY999"), f"/offer/{self.slug}?ref=NOBODY999"
		)
		self.assertIsNone(offers.get_offer(self.slug, "NOBODY999")["invitedBy"])
		self.assertEqual(offers.get_offer(self.slug, self.code.lower())["invitedBy"], "Lindiwe")
		self.assertIsNone(offers.get_offer(self.slug)["invitedBy"])

	def test_an_invalid_code_gives_no_name(self):
		for code in ("bad code!", "", "1' OR 1=1", 42):
			self.assertIsNone(referral_signup.get_referrer_first_name(code))

	def test_without_a_referral_campaign_the_standard_page_opens(self):
		frappe.set_user("Administrator")
		running = frappe.get_all(
			"Campaign", {"custom_reward_type": offers.REFERRAL_DISCOUNT}, ["name", "custom_end_date"]
		)
		try:
			for row in running:
				frappe.db.set_value("Campaign", row.name, "custom_end_date", "2020-01-01")
			self.assertEqual(
				referral_signup.get_referral_redirect(self.code), f"/offer/standard?ref={self.code}"
			)
		finally:
			for row in running:
				frappe.db.set_value("Campaign", row.name, "custom_end_date", row.custom_end_date)

	def test_the_share_link_stays_the_refer_page(self):
		self.assertEqual(
			referrals.get_referral(self.referrer)["url"], f"{frappe.utils.get_url()}/refer/{self.code}"
		)


class TestSignUpWithACode(ReferralCase):
	def test_sign_up_makes_a_signed_up_referral_with_the_campaign(self):
		result = self.sign_up()
		referral = self.referral()
		lead = frappe.db.get_value("CRM Lead", {"email": EMAIL})
		self.assertEqual(
			(referral.status, referral.referred_customer, referral.crm_lead, referral.campaign),
			("Signed up", result["customer"], lead, self.campaign),
		)
		friends = referrals.get_referral(self.referrer)["referrals"]
		self.assertEqual([(row["name"], row["status"]) for row in friends], [("Nomsa Guest", "Pending")])

	def test_an_unknown_code_signs_up_with_no_referral(self):
		self.sign_up(selection=self.selection(ref="NOBODY999"))
		self.assertIsNone(self.referral())

	def test_the_referrers_own_phone_is_refused(self):
		frappe.db.set_value("User", REFERRER_EMAIL, "mobile_no", PHONE)
		with self.assertRaises(frappe.ValidationError) as caught:
			self.sign_up()
		self.assertIn("could not create an account", str(caught.exception))
		self.assertIsNone(self.referral())

	def test_a_pending_referral_of_the_lead_is_completed_not_doubled(self):
		frappe.set_user("Administrator")
		lead = referral_signup.make_lead({"name": "Nomsa Guest", "email": EMAIL, "phone": PHONE})
		referral_signup.add_pending_referral(self.referrer, lead, "Nomsa Guest")
		frappe.set_user("Guest")
		result = self.sign_up()
		self.assertEqual(frappe.db.count("Customer Referral", {"crm_lead": lead}), 1)
		self.assertEqual(self.referral().referred_customer, result["customer"])


class TestFreeFirstCut(ReferralCase):
	def setUp(self):
		super().setUp()
		# The clean-up is offered only after "Longer than that" (spec 048 Decision 1)
		frappe.set_user("Administrator")
		campaign = frappe.get_doc("Campaign", self.campaign)
		campaign.append("custom_questions", make_question("lastcut", "long", "Add add-on", "SRV-CLEANUP"))
		campaign.save(ignore_permissions=True)
		frappe.set_user("Guest")

	def get_percents(self, result) -> set:
		return set(
			frappe.get_all(
				"Subscription Plan Detail", {"parent": result["subscription"], FIELD: [">", 0]}, pluck=FIELD
			)
		)

	def test_the_plan_marks_the_free_cut_as_lost_with_a_clean_up(self):
		quote = offer_quote.get_selection_quote(self.slug, self.selection())
		free_cut = next(deal for deal in quote["deals"] if deal["type"] == "Free first cut")
		self.assertTrue(free_cut["isLostWithCleanUp"])

	def test_the_first_cut_is_free_without_a_clean_up(self):
		self.assertEqual(self.get_percents(self.sign_up(selection=self.selection(answers={}))), {25})

	def test_choosing_the_clean_up_removes_the_free_first_cut(self):
		result = self.sign_up(selection=self.selection(answers={"lastcut": "long"}, add_ons=["SRV-CLEANUP"]))
		self.assertEqual(self.get_percents(result), set())

	def test_another_campaigns_free_cut_stays_with_a_clean_up(self):
		frappe.db.set_value("Campaign", self.campaign, "custom_reward_type", "")
		result = self.sign_up(selection=self.selection(answers={"lastcut": "long"}, add_ons=["SRV-CLEANUP"]))
		self.assertEqual(self.get_percents(result), {25})


class TestRequestsWithACode(ReferralCase):
	def test_a_waitlisted_friend_is_a_pending_referral_with_the_lead(self):
		answer = offer_quote.submit_request(
			self.slug, self.details(), self.selection(pin=OUTSIDE, package=None, add_ons=[])
		)
		self.assertEqual(answer["outcome"], "waitlist")
		referral = self.referral()
		self.assertEqual(
			(referral.status, referral.crm_lead, referral.campaign),
			("Pending", frappe.db.get_value("CRM Lead", {"email": EMAIL}), self.campaign),
		)

	def test_the_referrer_asking_for_themselves_makes_no_referral(self):
		frappe.db.set_value("User", REFERRER_EMAIL, "mobile_no", PHONE)
		offer_quote.submit_request(
			self.slug, self.details(), self.selection(pin=OUTSIDE, package=None, add_ons=[])
		)
		self.assertIsNone(self.referral())
		self.assertTrue(frappe.db.exists("CRM Lead", {"email": EMAIL}))


class TestSeed(FrappeTestCase):
	def test_the_seed_makes_one_referral_campaign_only_when_none_exists(self):
		existing = frappe.get_all("Campaign", {"custom_reward_type": offers.REFERRAL_DISCOUNT}, pluck="name")
		name = f"Refer a friend {frappe.generate_hash(length=5)}"
		try:
			for row in existing:
				frappe.db.set_value("Campaign", row, "custom_reward_type", "")
			with patch.object(referral_signup, "REFERRAL_CAMPAIGN", name):
				referral_signup.seed_referral_campaign()
				referral_signup.seed_referral_campaign()
			made = frappe.get_all("Campaign", {"custom_reward_type": offers.REFERRAL_DISCOUNT}, pluck="name")
			self.assertEqual(made, [name])
			campaign = frappe.get_doc("Campaign", name)
			self.assertEqual(
				(campaign.custom_referral_percent, campaign.custom_referral_cap),
				(
					frappe.db.get_single_value("Evergro Portal Settings", "referral_percent_per_friend"),
					frappe.db.get_single_value("Evergro Portal Settings", "referral_percent_cap"),
				),
			)
			self.assertEqual([row.deal_type for row in campaign.custom_deals], ["Free first cut"])
			self.assertTrue(campaign.custom_questions)
			self.assertEqual(offers.get_offer(campaign.custom_slug)["rewardLabel"], "First cut free")
		finally:
			if frappe.db.exists("Campaign", name):
				frappe.delete_doc("Campaign", name, force=True)
			for row in existing:
				frappe.db.set_value("Campaign", row, "custom_reward_type", offers.REFERRAL_DISCOUNT)
