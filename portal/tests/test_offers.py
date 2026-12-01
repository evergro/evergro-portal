import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.services.offers import get_campaign_reward_label, get_offer, get_reward_label
from portal.tests.utils import get_type_keys


def make_campaign(slug: str, **values):
	return frappe.get_doc(
		{
			"doctype": "Campaign",
			"campaign_name": f"Offer test {frappe.generate_hash(length=6)}",
			"naming_series": "SAL-CAM-.YYYY.-",
			"custom_slug": slug,
			"custom_headline": "First cut free",
			"custom_offer_text": "Sign up before Christmas.",
			"custom_reward_type": "Free first cut",
			**values,
		}
	).insert(ignore_permissions=True)


class TestOffer(FrappeTestCase):
	def test_a_running_offer_shows_its_page(self):
		make_campaign(
			"test-running", custom_hero_image="/files/hero.jpg", custom_end_date=add_days(nowdate(), 5)
		)
		offer = get_offer("Test-Running ")
		self.assertTrue(offer["isActive"])
		self.assertEqual(offer["headline"], "First cut free")
		self.assertEqual(offer["heroImage"], "/files/hero.jpg")
		self.assertEqual(offer["callToAction"], "Get my price")
		self.assertEqual(offer["rewardLabel"], "First cut free")
		self.assertEqual(set(offer), set(get_type_keys("Offer")) - {"isMembersOnly"})

	def test_ended_future_and_unknown_offers_say_the_same(self):
		make_campaign("test-ended", custom_end_date=add_days(nowdate(), -1))
		make_campaign("test-future", custom_start_date=add_days(nowdate(), 1))
		for slug in ("test-ended", "test-future", "no-such-offer", ""):
			self.assertEqual(set(get_offer(slug)), {"slug", "isActive"})
			self.assertFalse(get_offer(slug)["isActive"])

	def test_a_private_hero_image_is_left_out(self):
		make_campaign("test-private", custom_hero_image="/private/files/hero.jpg")
		self.assertIsNone(get_offer("test-private")["heroImage"])

	def test_reward_labels(self):
		self.assertEqual(get_reward_label("Discount %", 10), "10% off")
		self.assertIn("450", get_reward_label("Fixed price", 450))
		self.assertEqual(get_reward_label("Customer group", 0), "Member prices")
		self.assertIsNone(get_reward_label("", 0))

	def test_the_guest_method_answers_a_guest(self):
		from portal.api.promo import get_offer as api_get_offer

		make_campaign("test-guest")
		frappe.set_user("Guest")
		try:
			self.assertTrue(api_get_offer("test-guest")["isActive"])
		finally:
			frappe.set_user("Administrator")


class TestReferralReward(FrappeTestCase):
	def test_a_referral_campaign_labels_its_percent_per_friend(self):
		campaign = frappe._dict(
			custom_reward_type="Referral discount", custom_referral_percent=10, custom_reward_value=0
		)
		self.assertEqual(get_campaign_reward_label(campaign), "10% off for every friend who joins")

	def test_another_reward_type_ignores_the_referral_percent(self):
		campaign = frappe._dict(
			custom_reward_type="Discount %", custom_referral_percent=10, custom_reward_value=25
		)
		self.assertEqual(get_campaign_reward_label(campaign), "25% off")
