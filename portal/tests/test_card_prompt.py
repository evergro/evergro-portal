"""Home asks a customer with a collected plan and no card to save one (spec 071)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import portal as portal_api
from portal.services import card_prompt, home, sign_up_lock
from portal.tests.payment_utils import make_card
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import COMPANY, make_plan, make_service_item, make_subscription

COLLECTS = "portal.services.card_prompt.auto_charge_companies"
COMMERCIAL = "portal.services.card_prompt.is_commercial"
CHECKLIST = {"card": False, "billingDay": True}


class TestCardPrompt(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("card-prompt@example.com", "Card Prompt Customer")
		plan = make_plan("Card Prompt Plan", make_service_item("CARD-PROMPT-ITEM"), 500)
		cls.subscription = make_subscription(cls.customer, plan)

	def setUp(self):
		patcher = patch(COLLECTS, return_value=[COMPANY])
		self.collects = patcher.start()
		self.addCleanup(patcher.stop)

	def get_prompt(self, is_guide_shown: bool = False, **checklist):
		return card_prompt.get_card_prompt(self.customer, {**CHECKLIST, **checklist}, is_guide_shown)

	def test_a_running_plan_without_a_card_is_asked(self):
		self.assertEqual(self.get_prompt(), {"hasBillingDay": True})
		self.assertEqual(self.get_prompt(billingDay=False), {"hasBillingDay": False})

	def test_not_beside_the_setup_guide_which_asks_already(self):
		self.assertIsNone(self.get_prompt(is_guide_shown=True))

	def test_not_with_a_saved_card(self):
		make_card(self.customer)
		self.assertIsNone(self.get_prompt(card=home.has_active_card(self.customer)))

	def test_not_for_a_commercial_group(self):
		with patch(COMMERCIAL, return_value=True):
			self.assertIsNone(self.get_prompt())

	def test_not_when_nothing_collects_from_cards(self):
		self.collects.return_value = []
		self.assertIsNone(self.get_prompt())

	def test_not_for_a_locked_sign_up(self):
		sign_up_lock.mark_unpaid(self.customer)
		self.addCleanup(frappe.db.set_value, "Customer", self.customer, sign_up_lock.FLAG, 0)
		self.assertIsNone(self.get_prompt())

	def test_not_without_a_running_plan_or_when_it_is_ending(self):
		self.addCleanup(frappe.db.set_value, "Subscription", self.subscription, "cancel_at_period_end", 0)
		frappe.db.set_value("Subscription", self.subscription, "cancel_at_period_end", 1)
		self.assertIsNone(self.get_prompt())

	def test_a_commercial_customer_who_pays_by_eft_has_no_card_steps(self):
		frappe.set_user("card-prompt@example.com")
		self.addCleanup(frappe.set_user, "Administrator")
		with patch(COMMERCIAL, return_value=True):
			checklist = home.get_checklist(self.customer)
			self.assertEqual((checklist["card"], checklist["billingDay"]), (None, None))
			# A step that does not apply must not hold the setup guide open
			self.assertFalse(
				home.is_guide_open({**checklist, **dict.fromkeys(checklist, True), "card": None})
			)
			self.assertTrue(portal_api.get_customers()[0]["isByTransfer"])
		self.assertFalse(portal_api.get_customers()[0]["isByTransfer"])
