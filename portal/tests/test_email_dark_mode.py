import frappe
from frappe.email.email_body import get_formatted_html
from frappe.tests.utils import FrappeTestCase

from portal.services.shipped_records import get_rows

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

	def test_the_shell_colours_carry_a_gradient(self):
		html = get_formatted_html("Subject", "<p>Hello</p>")
		for colour in ("#073b24", "#e5d403", "#ffffff", "#f5f5f5"):
			# The inliner writes white short and puts a space after the comma
			short = "#fff" if colour == "#ffffff" else colour
			self.assertRegex(html, rf"linear-gradient\(({colour}|{short}), ?({colour}|{short})\)")

	def test_the_shipped_invite_is_the_branded_design(self):
		(invite,) = [row for row in get_rows("email_template.json") if row["name"] == "Portal Invite"]
		html = invite["response_html"]
		for part in ("Logo%20Landscape%20White.png", "#073b24", "The Evergro Landscapers team", "{{ link }}"):
			self.assertIn(part, html)
		self.assertIn(f"background-image:linear-gradient({BRAND_GREEN},{BRAND_GREEN})", html)

	def test_invite_button_has_a_gradient_beside_its_background_colour(self):
		template = frappe.get_doc("Email Template", "Portal Invite")
		self.assertIn(f"background:{BRAND_GREEN}", template.response_html)
		self.assertIn(
			f"background-image:linear-gradient({BRAND_GREEN},{BRAND_GREEN})", template.response_html
		)
