import frappe
from frappe.email.email_body import get_formatted_html
from frappe.tests.utils import FrappeTestCase

BRAND_GREEN = "#1f7a4d"


class TestEmailDarkMode(FrappeTestCase):
	def test_standard_template_comes_from_the_portal_app(self):
		source = frappe.get_template("templates/emails/standard.html").filename
		self.assertIn("/apps/portal/", source)

	def test_site_emails_ask_for_light_colours_only(self):
		html = get_formatted_html("Subject", "<p>Hello</p>")
		self.assertIn('<meta name="color-scheme" content="light only"', html)
		self.assertIn('<meta name="supported-color-schemes" content="light only"', html)
		self.assertIn("color-scheme:light only", html)

	def test_invite_button_has_a_gradient_beside_its_background_colour(self):
		template = frappe.get_doc("Email Template", "Portal Invite")
		self.assertIn(f"background:{BRAND_GREEN}", template.response_html)
		self.assertIn(
			f"background-image:linear-gradient({BRAND_GREEN},{BRAND_GREEN})", template.response_html
		)
