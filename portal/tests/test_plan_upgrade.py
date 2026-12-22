"""Upgrade a yard maintenance plan through its quote (spec 065)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import getdate

from portal.api import plan as plan_api
from portal.services import plan_access, plan_pause, plan_upgrade, quote_accept, quote_choices, quote_link
from portal.tests.plan_utils import make_running_plan
from portal.tests.utils import make_customer_with_login

EMAIL = "upgrade-plan@example.com"
SETTINGS = "Evergro Portal Settings"


class TestUpgrade(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value(SETTINGS, "quote_approval_limit", 0)
		self.customer, self.address, self.name = make_running_plan(EMAIL, "1 Upgrade Road")

	def tearDown(self):
		frappe.set_user("Administrator")

	def subscription(self):
		return frappe.get_doc("Subscription", self.name)

	def quotation(self, link: dict):
		return frappe.get_doc("Quotation", link["quotation"])

	def test_a_yard_maintenance_plan_can_upgrade_and_the_state_says_so(self):
		self.assertTrue(plan_upgrade.can_upgrade(self.subscription()))
		self.assertTrue(plan_access.get_state(self.subscription())["canUpgrade"])

	def test_the_link_opens_a_quote_that_offers_only_dearer_plans(self):
		link = plan_upgrade.get_link(self.name, self.customer)
		self.assertTrue(link["url"].startswith(f"/quote/{link['quotation']}?key="))
		quotation = self.quotation(link)
		self.assertEqual((quotation.docstatus, quotation.party_name), (1, self.customer))
		now, options = plan_upgrade.get_dearer_options(
			self.subscription(), frappe.get_doc("Address", self.address)
		)
		self.assertTrue(options)
		self.assertTrue(all(price > now for _package, _frequency, price in options))
		offered = quote_choices.get_groups(quotation)[quote_choices.PLAN_GROUP]
		self.assertEqual(set(offered), {quote_choices.make_option_id(p, f) for p, f, _price in options})
		self.assertNotIn(quote_choices.make_option_id("PKG-STANDARD", "Weekly"), offered)
		# The page the link opens
		self.assertEqual(
			quote_link.get_valid_quotation(quotation.name, link["url"].split("key=")[1]).name, quotation.name
		)

	def test_the_quote_page_says_it_is_an_upgrade_and_a_new_plan_quote_does_not(self):
		link = plan_upgrade.get_link(self.name, self.customer)
		quotation = self.quotation(link)
		self.assertTrue(quote_link.serialize_quote(quotation)["isUpgrade"])
		frappe.db.set_value("Subscription", self.name, "status", "Cancelled")
		self.assertFalse(quote_link.serialize_quote(self.quotation(link))["isUpgrade"])

	def test_a_second_tap_reuses_the_open_quote(self):
		first = plan_upgrade.get_link(self.name, self.customer)
		self.assertEqual(plan_upgrade.get_link(self.name, self.customer)["quotation"], first["quotation"])

	def test_accepting_changes_the_plan_from_the_next_period_and_makes_no_second_subscription(self):
		link = plan_upgrade.get_link(self.name, self.customer)
		quotation = self.quotation(link)
		pick = quote_choices.get_recommended(quotation)[0]
		before = frappe.db.count("Subscription", {"custom_service_address": self.address})
		result = quote_accept.accept_quotation(quotation, "Test Customer", [], None, choices=[pick])
		self.assertEqual(result["next"], "upgrade")
		self.assertEqual(frappe.db.count("Subscription", {"custom_service_address": self.address}), before)
		subscription = self.subscription()
		self.assertEqual(
			getdate(subscription.custom_pending_change_from), plan_access.get_next_period_start(subscription)
		)
		self.assertEqual(result["startDate"], str(subscription.custom_pending_change_from))
		self.assertEqual(frappe.db.get_value("Quotation", quotation.name, "custom_subscription"), self.name)
		# One change at a time, and a plan with a change waiting is not offered Upgrade again
		self.assertFalse(plan_upgrade.can_upgrade(subscription))

	def test_a_plan_with_no_package_cannot_upgrade(self):
		with patch.object(plan_upgrade.plan_change, "get_package_row", return_value=None):
			self.assertIn("yard maintenance", plan_upgrade.get_problem(self.subscription()))
			self.assertFalse(plan_upgrade.can_upgrade(self.subscription()))

	def test_a_plan_that_is_ending_or_paused_or_waiting_cannot_upgrade(self):
		frappe.db.set_value("Subscription", self.name, "cancel_at_period_end", 1)
		self.assertIn("ending", plan_upgrade.get_problem(self.subscription()))
		frappe.db.set_value("Subscription", self.name, "cancel_at_period_end", 0)
		plan_pause.pause(self.name, self.customer, 1)
		self.assertIn("paused", plan_upgrade.get_problem(self.subscription()))
		with self.assertRaises(plan_upgrade.UpgradeNotAllowed):
			plan_upgrade.get_link(self.name, self.customer)

	def test_the_top_plan_cannot_upgrade(self):
		top = {"package": "PKG-PREMIUM", "frequency": "Weekly"}
		with patch.object(plan_upgrade.plan_change, "get_current", return_value=top):
			self.assertIn("top plan", plan_upgrade.get_problem(self.subscription()))

	def test_another_customers_plan_is_not_found(self):
		other = make_customer_with_login("upgrade-other@example.com", "Upgrade Other")
		with self.assertRaises(frappe.DoesNotExistError):
			plan_upgrade.get_link(self.name, other)
		frappe.set_user("upgrade-other@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			plan_api.get_upgrade_link(self.name)

	def test_another_customers_quote_is_not_reused_or_opened(self):
		link = plan_upgrade.get_link(self.name, self.customer)
		other = make_customer_with_login("upgrade-other2@example.com", "Upgrade Other Two")
		self.assertIsNone(plan_upgrade.find_open_quote(other, self.address, set()))
		from portal.services import quote_portal

		with self.assertRaises(frappe.PermissionError):
			quote_portal.get_owned_quotation(other, link["quotation"])

	def test_a_guest_is_refused(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			plan_api.get_upgrade_link(self.name)

	def test_there_is_no_downgrade_or_change_endpoint(self):
		for name in ("get_change_options", "get_change_preview", "change_plan"):
			self.assertFalse(hasattr(plan_api, name))
