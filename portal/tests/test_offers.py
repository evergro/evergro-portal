from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.services import offers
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
		self.assertEqual(get_reward_label("Free first cut", 0), "First cut free")
		self.assertEqual(get_reward_label("Discount %", 10), "10% off")
		self.assertIn("450", get_reward_label("Fixed price", 450))
		self.assertIsNone(get_reward_label("Customer group", 0))
		self.assertEqual(get_reward_label("Referral discount", 7.5), "7.5% off for every friend who joins")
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


class TestStandardPage(FrappeTestCase):
	def test_standard_is_a_public_page_with_no_reward_dates_or_deal(self):
		from portal.services import offer_catalogue

		offer_catalogue.seed_standard_prices()
		name = frappe.db.get_value("Campaign", {"campaign_name": offers.STANDARD_NAME})
		frappe.db.set_value(
			"Campaign",
			name,
			{"custom_reward_type": "Discount %", "custom_reward_value": 10, "custom_end_date": "2020-01-01"},
		)
		offer = offers.get_offer("standard")
		self.assertTrue(offer["isActive"])
		self.assertIsNone(offer["rewardLabel"])
		self.assertIsNone(offer["endsOn"])
		self.assertIn("<h3>", offer["terms"])
		self.assertNotIn("first cut", offer["terms"].lower())

	def test_an_unknown_or_ended_address_is_not_a_live_page(self):
		self.assertFalse(offers.is_live_page("no-such-offer"))
		self.assertFalse(offers.is_live_page(""))

	def test_terms_keep_headings_and_drop_scripts_and_bad_links(self):
		html = offers.get_terms('<h3>A</h3><script>x()</script><a href="javascript:1" onclick="y()">l</a>')
		self.assertIn("<h3>A</h3>", html)
		self.assertNotIn("script", html.replace("x()", ""))
		self.assertNotIn("javascript", html)
		self.assertNotIn("onclick", html)

	def test_the_server_sends_an_ended_offer_to_the_default_offer_in_one_hop(self):
		from portal.www.portal.index import redirect_to_standard_offer

		make_campaign("test-gone-by", custom_end_date=add_days(nowdate(), -1))
		with self.assertRaises(frappe.Redirect):
			redirect_to_standard_offer("/offer/test-gone-by")
		self.assertEqual(frappe.local.flags.redirect_location, offers.get_default_offer_path())
		with self.assertRaises(frappe.Redirect):
			redirect_to_standard_offer("/offer/test-gone-by/address")
		self.assertEqual(frappe.local.flags.redirect_location, offers.get_default_offer_path("address"))
		redirect_to_standard_offer("/offer/standard")
		redirect_to_standard_offer("/portal/home")

	def test_an_address_that_names_no_offer_is_a_404(self):
		from portal.www.portal.index import redirect_to_standard_offer

		for path in ("/offer/no-such-offer", "/offer/no-such-offer/address"):
			with self.assertRaises(frappe.PageDoesNotExistError):
				redirect_to_standard_offer(path)

	def test_the_bare_offer_promo_and_start_addresses_go_to_the_default_offer(self):
		from portal.www.portal.index import redirect_to_standard_offer

		for path, rest in (
			("/offer", ""),
			("/offer/", ""),
			("/promo", ""),
			("/promo/", ""),
			("/start", ""),
			("/start/questions", "questions"),
		):
			with self.assertRaises(frappe.Redirect, msg=path):
				redirect_to_standard_offer(path)
			target = frappe.local.flags.redirect_location
			self.assertEqual(target, offers.get_default_offer_path(rest), path)
			self.assertNotIn(target.rstrip("/").split("/")[-1], ("offer", "promo", "start"), "no loop")

	def test_the_default_offer_comes_from_the_data(self):
		make_campaign("test-default-a", custom_audience="Existing clients")
		make_campaign("test-default-b", custom_reward_type="Referral discount", custom_referral_percent=10)
		make_campaign("test-default-c")
		with patch.object(offers, "is_live_page", return_value=False):
			slug = offers.get_default_offer_slug()
			self.assertNotIn(slug, ("test-default-a", "test-default-b"))
			self.assertEqual(offers.get_default_offer_path("plan"), f"/offer/{slug}/plan")
			with patch.object(frappe, "get_all", return_value=[]):
				self.assertIsNone(offers.get_default_offer_slug())
				self.assertEqual(offers.get_default_offer_path(), "/")
		with patch.object(offers, "is_live_page", return_value=True):
			self.assertEqual(offers.get_default_offer_slug(), "standard")
