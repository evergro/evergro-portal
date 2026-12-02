"""A campaign's own questions, effects and deals (spec 025, Phase 2)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.services import offer_catalogue, offer_flow
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_offers import make_campaign


def make_question(key, answer, effect="Nothing", value="", **values):
	return {
		"question_key": key,
		"question": f"{key}?",
		"answer_key": answer,
		"answer_label": answer.title(),
		"effect": effect,
		"effect_value": value,
		**values,
	}


class TestFlow(FrappeTestCase):
	def setUp(self):
		use_notes_rates()

	def test_questions_group_their_answers_in_order(self):
		campaign = make_campaign(
			"flow-order",
			custom_questions=[
				make_question("dog", "yes", "Add add-on", "SRV-POOP-SCOOP-ADDON"),
				make_question("pool", "yes", "Add add-on", "SRV-POOL-SKIM-ADDON"),
				make_question("dog", "no"),
			],
		)
		flow = offer_flow.get_flow("flow-order")
		self.assertEqual([question["key"] for question in flow["questions"]], ["dog", "pool"])
		self.assertEqual([answer["key"] for answer in flow["questions"][0]["answers"]], ["yes", "no"])
		self.assertEqual(campaign.name, offer_flow.get_campaign_name("Flow-Order "))

	def test_an_answer_asking_to_measure_names_the_measure(self):
		make_campaign(
			"flow-measure", custom_questions=[make_question("beds", "yes", "Ask to measure", "beds")]
		)
		answer = offer_flow.get_flow("flow-measure")["questions"][0]["answers"][0]
		self.assertEqual(answer["measure"], "beds")

	def test_a_campaign_with_no_address_gets_a_long_random_one(self):
		first = make_campaign(None, campaign_name=f"Slug one {frappe.generate_hash(length=5)}")
		second = make_campaign(None, campaign_name=f"Slug two {frappe.generate_hash(length=5)}")
		self.assertGreaterEqual(len(first.custom_slug), 32)
		self.assertNotEqual(first.custom_slug, second.custom_slug)
		self.assertTrue(offer_flow.get_flow(first.custom_slug)["offer"]["isActive"])

	def test_a_chosen_address_is_kept(self):
		self.assertEqual(make_campaign("my-chosen-address").custom_slug, "my-chosen-address")

	def test_unknown_and_ended_campaigns_have_no_questions(self):
		make_campaign("flow-ended", custom_end_date=add_days(nowdate(), -1))
		for slug in ("flow-ended", "no-such-flow"):
			self.assertEqual(offer_flow.get_flow(slug)["questions"], [])
			self.assertFalse(offer_flow.get_flow(slug)["offer"]["isActive"])

	def test_effects_follow_the_answers_and_ignore_strangers(self):
		campaign = make_campaign(
			"flow-effects",
			custom_questions=[
				make_question("goal", "green", "Suggest package", "PKG-PREMIUM"),
				make_question("frequency", "fortnightly", "Set frequency", "Fortnightly"),
				make_question("dog", "yes", "Add add-on", "SRV-POOP-SCOOP-ADDON"),
				make_question("paving", "yes", "Ask to measure", "paving"),
			],
		)
		effects = offer_flow.get_effects(
			campaign.name,
			{"goal": "green", "frequency": "fortnightly", "dog": "yes", "paving": "no", "other": "yes"},
		)
		self.assertEqual(effects["packages"], ["PKG-PREMIUM"])
		self.assertEqual(effects["frequency"], "Fortnightly")
		self.assertEqual(effects["addOns"], ["SRV-POOP-SCOOP-ADDON"])
		self.assertEqual(effects["measures"], [])

	def test_a_bad_effect_is_refused_when_staff_save(self):
		for question in (
			make_question("dog", "yes", "Add add-on", "SVC-PAVE"),
			make_question("goal", "x", "Suggest package", "SRV-POOP-SCOOP-ADDON"),
			make_question("frequency", "x", "Set frequency", "Monthly"),
			make_question("beds", "yes", "Ask to measure", "roof"),
		):
			with self.assertRaises(frappe.ValidationError):
				make_campaign(f"flow-bad-{frappe.generate_hash(length=4)}", custom_questions=[question])

	def test_the_same_answer_twice_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			make_campaign(
				"flow-twice", custom_questions=[make_question("dog", "yes"), make_question("dog", "yes")]
			)

	def test_a_deal_needs_what_its_type_needs(self):
		for deal in (
			{"deal_type": "Free add-on", "label": "Free"},
			{"deal_type": "Coupon Code", "label": "Code"},
			{"deal_type": "Percent off first month", "label": "Off", "value": 0},
			{"deal_type": "Free first cut", "label": "Cut", "requires_answer": "goal"},
		):
			with self.assertRaises(frappe.ValidationError):
				make_campaign(f"flow-deal-{frappe.generate_hash(length=4)}", custom_deals=[deal])

	def test_the_standard_flow_has_the_questions_and_no_deals(self):
		offer_catalogue.seed_standard_prices()
		offer_catalogue.seed_standard_prices()
		flow = offer_flow.get_flow("standard")
		self.assertTrue(flow["offer"]["isActive"])
		self.assertEqual(frappe.db.count("Campaign", {"campaign_name": "Standard prices"}), 1)
		self.assertEqual(
			frappe.db.count("Campaign Deal", {"parent": offer_flow.get_campaign_name("standard")}), 0
		)

	def test_the_answers_give_reasons_for_the_recommendation(self):
		if not frappe.db.exists("Campaign", {"campaign_name": "Spring special"}):
			make_campaign("flow-spring", campaign_name="Spring special")
		offer_catalogue.seed_spring_special()
		name = frappe.db.get_value("Campaign", {"campaign_name": "Spring special"})
		effects = offer_flow.get_effects(name, {"home": "both", "lastcut": "long", "goal": "kids"})
		self.assertEqual(set(effects["addOns"]), {"SRV-BUNDLE-POOP-POOL-ADDON", "SRV-CLEANUP"})
		self.assertEqual(len(effects["reasons"]), 3)
		questions = offer_flow.get_questions(name)
		self.assertTrue(questions[0]["leadIn"])
		self.assertTrue(questions[0]["answers"][0]["reply"])

	def test_the_spring_special_seed_twice_leaves_one_copy(self):
		if not frappe.db.exists("Campaign", {"campaign_name": "Spring special"}):
			make_campaign("flow-spring", campaign_name="Spring special")
		offer_catalogue.seed_spring_special()
		offer_catalogue.seed_spring_special()
		name = frappe.db.get_value("Campaign", {"campaign_name": "Spring special"})
		keys = [question["key"] for question in offer_flow.get_questions(name)]
		self.assertEqual(
			keys,
			[
				"goal",
				"today",
				"lastcut",
				"bother",
				"home",
				"beds",
				"paving",
				"frequency",
				"access",
				"wow",
			],
		)
		self.assertEqual(frappe.db.count("Campaign Deal", {"parent": name}), 1)
