"""The staff setup guide on the Evergro workspace: steps tick from real data (spec 031)."""

import json
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import setup_guide
from portal.tests.test_route_zones import SQUARE, make_zone
from portal.tests.utils import make_customer_with_login


def step_is_complete(step: str) -> bool:
	return bool(frappe.db.get_value("Onboarding Step", step, "is_complete"))


class SetupGuideCase(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Route Zone")
		self.company = setup_guide.get_default_company()
		self.contacts = frappe.db.get_value(
			"Company", self.company, ["phone_no", setup_guide.COMPANY_WHATSAPP], as_dict=True
		)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.set_value("Company", self.company, self.contacts)


class TestShippedGuide(SetupGuideCase):
	def test_the_workspace_shows_the_onboarding_with_zones_first(self):
		content = json.loads(frappe.db.get_value("Workspace", "Evergro", "content"))
		self.assertEqual(content[0]["data"]["onboarding_name"], setup_guide.ONBOARDING)
		onboarding = frappe.get_doc("Module Onboarding", setup_guide.ONBOARDING)
		self.assertEqual(
			[row.step for row in onboarding.steps][: len(setup_guide.CHECKS)], list(setup_guide.CHECKS)
		)
		self.assertEqual(onboarding.steps[0].step, "Draw your Route Zones")
		self.assertIn("Sales Manager", onboarding.get_allowed_roles())

	def test_every_step_of_the_guide_has_a_check(self):
		steps = [row.step for row in frappe.get_doc("Module Onboarding", setup_guide.ONBOARDING).steps]
		self.assertEqual(steps, list(setup_guide.CHECKS))

	def test_a_customer_does_not_see_the_workspace_or_the_guide(self):
		from frappe.desk.desktop import Workspace, get_workspace_sidebar_items

		make_customer_with_login("setup-guide-customer@example.com", "Guide Customer")
		frappe.set_user("setup-guide-customer@example.com")
		names = [page["name"] for page in get_workspace_sidebar_items()["pages"]]
		self.assertNotIn("Evergro", names)
		workspace = Workspace({"name": "Evergro", "title": "Evergro", "public": 1}, minimal=True)
		self.assertFalse(workspace.is_permitted())
		onboarding = frappe.get_doc("Module Onboarding", setup_guide.ONBOARDING)
		self.assertFalse(set(onboarding.get_allowed_roles()) & set(frappe.get_roles()))

	def test_a_sales_manager_sees_the_workspace(self):
		from frappe.desk.desktop import get_workspace_sidebar_items

		email = "setup-guide-staff@example.com"
		if not frappe.db.exists("User", email):
			frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": "Guide",
					"roles": [{"role": "Sales Manager"}],
				}
			).insert(ignore_permissions=True)
		frappe.set_user(email)
		self.assertIn("Evergro", [page["name"] for page in get_workspace_sidebar_items()["pages"]])


class TestChecks(SetupGuideCase):
	def test_a_zone_ticks_step_one_and_deleting_it_clears_it(self):
		setup_guide.refresh()
		self.assertFalse(step_is_complete("Draw your Route Zones"))
		zone = make_zone("Guide zone", SQUARE)
		self.assertTrue(step_is_complete("Draw your Route Zones"))
		frappe.delete_doc("Route Zone", zone)
		self.assertFalse(step_is_complete("Draw your Route Zones"))

	def test_an_inactive_zone_or_one_without_a_boundary_does_not_count(self):
		zone = make_zone("Guide zone", SQUARE)
		frappe.db.set_value("Route Zone", zone, "is_active", 0)
		self.assertFalse(setup_guide.has_route_zone())
		frappe.db.set_value("Route Zone", zone, {"is_active": 1, "boundary": "[]"})
		self.assertFalse(setup_guide.has_route_zone())

	def test_the_map_key_is_only_checked_for_being_set(self):
		with patch.dict(frappe.conf, {"google_maps_api_key": ""}):
			self.assertFalse(setup_guide.has_map_key())
		with patch.dict(frappe.conf, {"google_maps_api_key": "a-key"}):
			self.assertTrue(setup_guide.has_map_key())

	def test_the_company_needs_both_phone_and_whatsapp(self):
		company = frappe.get_doc("Company", self.company)
		company.phone_no = "011 555 0100"
		company.set(setup_guide.COMPANY_WHATSAPP, "")
		company.save()
		self.assertFalse(step_is_complete("Add the company phone and WhatsApp"))
		company.set(setup_guide.COMPANY_WHATSAPP, "27825550100")
		company.save()
		self.assertTrue(step_is_complete("Add the company phone and WhatsApp"))

	def test_the_guide_is_complete_only_when_every_step_is(self):
		states = dict.fromkeys(setup_guide.CHECKS, True)
		with patch.object(setup_guide, "get_step_states", return_value=states):
			setup_guide.refresh()
		self.assertTrue(frappe.db.get_value("Module Onboarding", setup_guide.ONBOARDING, "is_complete"))
		states["Check the map key"] = False
		with patch.object(setup_guide, "get_step_states", return_value=states):
			setup_guide.refresh()
		self.assertFalse(frappe.db.get_value("Module Onboarding", setup_guide.ONBOARDING, "is_complete"))

	def test_a_click_in_the_guide_cannot_tick_a_step_without_the_data(self):
		setup_guide.update_onboarding_step("Draw your Route Zones", "is_complete", 1)
		self.assertFalse(step_is_complete("Draw your Route Zones"))
		setup_guide.update_onboarding_step("Draw your Route Zones", "is_skipped", 1)
		self.assertTrue(frappe.db.get_value("Onboarding Step", "Draw your Route Zones", "is_skipped"))
		frappe.db.set_value("Onboarding Step", "Draw your Route Zones", "is_skipped", 0)

	def test_the_guide_buttons_use_the_override(self):
		self.assertEqual(
			frappe.get_hooks("override_whitelisted_methods")["frappe.desk.desktop.update_onboarding_step"],
			["portal.services.setup_guide.update_onboarding_step"],
		)


class TestOtherSteps(SetupGuideCase):
	"""Each check of steps 4 to 11 both ways. A change is undone through a savepoint, so the test site keeps its data."""

	def setUp(self):
		super().setUp()
		from portal.services import offer_catalogue

		offer_catalogue.seed()
		frappe.db.savepoint("setup_guide_test")

	def tearDown(self):
		frappe.db.rollback(save_point="setup_guide_test")
		super().tearDown()

	def test_a_slice_without_a_valid_price_clears_the_area_prices(self):
		self.assertTrue(setup_guide.has_area_prices())
		frappe.db.set_value(
			"Item Price",
			{"item_code": "SVC-LAWN-SM", "price_list": "Standard Selling"},
			"valid_upto",
			"2020-01-01",
		)
		self.assertFalse(setup_guide.has_area_prices())

	def test_the_limits_need_rows_and_a_weekly_minimum(self):
		frappe.db.set_single_value(setup_guide.SETTINGS, "weekly_minimum_per_visit", 250)
		self.assertTrue(setup_guide.has_area_limits())
		frappe.db.set_single_value(setup_guide.SETTINGS, "weekly_minimum_per_visit", 0)
		self.assertFalse(setup_guide.has_area_limits())

	def test_three_package_bundles_are_needed(self):
		self.assertTrue(setup_guide.has_packages())
		frappe.db.set_value("Product Bundle", {"new_item_code": "PKG-PREMIUM"}, "disabled", 1)
		self.assertFalse(setup_guide.has_packages())

	def test_an_add_on_without_a_price_clears_the_add_ons(self):
		before = setup_guide.has_add_on_prices()
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "GUIDE-ADDON",
				"item_group": setup_guide.ADD_ONS_GROUP,
				"stock_uom": "Nos",
				"is_stock_item": 0,
			}
		).insert()
		self.assertFalse(setup_guide.has_add_on_prices())
		frappe.get_doc(
			{
				"doctype": "Item Price",
				"item_code": "GUIDE-ADDON",
				"price_list": "Standard Selling",
				"price_list_rate": 100,
			}
		).insert()
		self.assertEqual(setup_guide.has_add_on_prices(), before)

	def test_a_running_new_clients_campaign_with_questions_is_needed(self):
		from portal.tests.test_offer_flow import make_question
		from portal.tests.test_offers import make_campaign

		make_campaign(
			"guide-questions", custom_questions=[make_question("goal", "tidy", "Set frequency", "Weekly")]
		)
		self.assertTrue(setup_guide.has_offer_questions())
		with patch.object(setup_guide.offers, "is_running", return_value=False):
			self.assertFalse(setup_guide.has_offer_questions())

	def test_the_agent_and_the_group_are_both_needed(self):
		frappe.db.set_single_value(setup_guide.SETTINGS, "quote_follow_up_agent", "Administrator")
		frappe.db.set_single_value(setup_guide.SETTINGS, "referral_item_group", "Services")
		self.assertTrue(setup_guide.has_follow_up_settings())
		frappe.db.set_single_value(setup_guide.SETTINGS, "quote_follow_up_agent", None)
		self.assertFalse(setup_guide.has_follow_up_settings())

	def test_every_active_zone_needs_a_crew_and_the_company_a_target_rate(self):
		zone = make_zone("Guide crew zone", SQUARE)
		frappe.db.set_value("Company", self.company, setup_guide.COMPANY_TARGET_RATE, 200)
		self.assertFalse(setup_guide.has_crews_and_target_rate())
		crew = frappe.get_doc({"doctype": "Employee Group", "employee_group_name": "Guide crew"}).insert()
		frappe.db.set_value("Route Zone", zone, "crew", crew.name)
		self.assertTrue(setup_guide.has_crews_and_target_rate())
		frappe.db.set_value("Company", self.company, setup_guide.COMPANY_TARGET_RATE, 0)
		self.assertFalse(setup_guide.has_crews_and_target_rate())

	def test_one_customer_with_a_login_is_enough(self):
		make_customer_with_login("setup-guide-invited@example.com", "Invited Customer")
		self.assertTrue(setup_guide.has_invited_customer())
		frappe.db.delete("Portal User", {"parenttype": "Customer"})
		self.assertFalse(setup_guide.has_invited_customer())

	def test_saving_a_watched_record_refreshes_the_step(self):
		frappe.db.set_single_value(setup_guide.SETTINGS, "weekly_minimum_per_visit", 0)
		setup_guide.refresh()
		self.assertFalse(step_is_complete("Check the area rate limits and minimums"))
		settings = frappe.get_single(setup_guide.SETTINGS)
		settings.weekly_minimum_per_visit = 250
		settings.save()
		self.assertTrue(step_is_complete("Check the area rate limits and minimums"))
