"""The clean-up follows the last-cut answer, on the server (spec 048 Decision 1)."""

import frappe

from portal.patches import add_clean_up_after_a_month
from portal.services import offer_pricing, offer_questions, offer_sign_up, offers
from portal.tests.test_offer_api import PIN, SHAPES
from portal.tests.test_offer_flow import make_question
from portal.tests.test_offer_sign_up import SignUpCase

CLEAN_UP = offer_pricing.CLEAN_UP
MONTH = ("lastcut", "month")


class TestCleanUpRule(SignUpCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		campaign = frappe.get_doc("Campaign", offers.find_campaign_name(self.slug))
		campaign.append("custom_questions", make_question("lastcut", "long", "Add add-on", CLEAN_UP))
		campaign.append("custom_questions", make_question("lastcut", "recent", "Nothing", ""))
		campaign.save(ignore_permissions=True)
		frappe.set_user("Guest")

	def get_clean_up(self, answer: str):
		quote = self.quote({"lastcut": answer})
		return next((row for row in quote["addOns"] if row["id"] == CLEAN_UP), None)

	def test_longer_than_that_makes_it_required(self):
		clean_up = self.get_clean_up("long")
		self.assertTrue(clean_up["isRequired"])
		self.assertTrue(clean_up["isSuggested"])

	def test_a_month_since_the_last_cut_adds_it_in_the_seeded_questions(self):
		row = next(
			row for row in offer_questions.get_rows() if (row["question_key"], row["answer_key"]) == MONTH
		)
		self.assertEqual((row["effect"], row["effect_value"]), ("Add add-on", CLEAN_UP))
		recent = next(row for row in offer_questions.get_rows() if row["answer_key"] == "recent")
		self.assertEqual(recent["effect"], "Nothing")

	def test_the_patch_changes_only_an_unedited_month_answer(self):
		frappe.set_user("Administrator")
		campaign = frappe.get_doc("Campaign", offers.find_campaign_name(self.slug))
		row = make_question("lastcut", "month", "Nothing", "")
		campaign.append("custom_questions", {**row, "answer_reply": "Not too far gone."})
		campaign.save(ignore_permissions=True)
		name = campaign.custom_questions[-1].name

		def run_on(reply: str) -> str:
			values = {"effect": "Nothing", "effect_value": "", "answer_reply": reply}
			frappe.db.set_value("Campaign Question", name, values)
			add_clean_up_after_a_month.execute()
			add_clean_up_after_a_month.execute()
			return frappe.db.get_value("Campaign Question", name, "effect")

		self.assertEqual(run_on("Staff wrote this."), "Nothing")
		self.assertEqual(run_on("Not too far gone."), "Add add-on")

	def test_any_other_answer_hides_it(self):
		self.assertIsNone(self.get_clean_up("recent"))
		self.assertIsNone(self.get_clean_up(""))

	def test_other_add_ons_are_not_required(self):
		quote = self.quote({"lastcut": "long"})
		self.assertFalse(any(row["isRequired"] for row in quote["addOns"] if row["id"] != CLEAN_UP))

	def test_sign_up_adds_a_required_clean_up_the_browser_left_out(self):
		selection = self.selection(answers={"lastcut": "long"}, add_ons=[])
		chosen = offer_sign_up.get_valid_choice(self.slug, selection)
		self.assertEqual(chosen["addOns"], [CLEAN_UP])

	def test_a_clean_up_without_the_answer_is_refused(self):
		selection = self.selection(answers={"lastcut": "recent"}, add_ons=[CLEAN_UP], pin=PIN, shapes=SHAPES)
		with self.assertRaises(offer_sign_up.SignUpRefused):
			offer_sign_up.get_valid_choice(self.slug, selection)
