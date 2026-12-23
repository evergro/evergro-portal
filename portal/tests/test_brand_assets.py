"""The real logo in the Desk and in emails (spec 025, owner 2026-12-02)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.patches import set_desk_brand_assets


class TestBrandAssets(FrappeTestCase):
	def test_the_patch_fills_empty_logos_and_keeps_a_chosen_one(self):
		frappe.db.set_single_value("Navbar Settings", "app_logo", "")
		set_desk_brand_assets.execute()
		set_desk_brand_assets.execute()
		self.assertEqual(
			frappe.db.get_single_value("Navbar Settings", "app_logo"), set_desk_brand_assets.APP_LOGO
		)
		frappe.db.set_single_value("Navbar Settings", "app_logo", "/files/chosen.png")
		set_desk_brand_assets.execute()
		self.assertEqual(frappe.db.get_single_value("Navbar Settings", "app_logo"), "/files/chosen.png")

	def test_the_email_wraps_use_the_real_wordmark_not_frappes(self):
		path = frappe.get_app_path("portal", "templates", "emails", "evergro_header.html")
		html = open(path).read()
		self.assertIn("Logo%20Landscape%20White.png", html)
		self.assertNotIn("frappe-framework-logo", html)
