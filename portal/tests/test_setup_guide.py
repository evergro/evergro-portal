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
