"""The shell around every email (spec 068): one header and one footer, the sender card and the body blocks."""

import frappe
from frappe.email.email_body import get_formatted_html
from frappe.tests.utils import FrappeTestCase
from frappe.utils import now_datetime

from portal.patches import remove_second_email_footer
from portal.services import email_shell, message_blocks, shipped_records

HEADERS = ("Logo%20Landscape%20White.png", ">evergro</p>")
FOOTERS = ("All rights reserved", "lawn care in Gauteng")
CARD = 'class="evergro-sender-card"'
OLD_FOOTER = '<p style="color:#8bc53f">@evergrolandscapers</p><p>All rights reserved.</p>'


def render(content: str) -> str:
	return get_formatted_html("Subject", content)


def count(html: str, markers: tuple) -> int:
	return sum(html.count(marker) for marker in markers)


class TestEmailShell(FrappeTestCase):
	def assert_one_header_and_footer(self, html: str, name: str = ""):
		self.assertEqual(count(html, HEADERS), 1, name)
		self.assertEqual(count(html, FOOTERS), 1, name)

	def test_every_shipped_record_has_one_header_and_one_footer(self):
		for file in shipped_records.FILES:
			for row in shipped_records.get_rows(file):
				body = row.get("message") or row.get("response_html")
				self.assert_one_header_and_footer(render(body), row["name"])

	def test_a_plain_message_gets_the_header_team_card_and_footer(self):
		html = render("<p>Your lawn was cut today.</p>")
		self.assert_one_header_and_footer(html)
		self.assertEqual(html.count(CARD), 1)
		self.assertIn("The Evergro Landscapers team", html)
		self.assertIn("Your Friendly Neighbourhood Landscapers", html)
		self.assertIn(f"&#169; {now_datetime().year} Evergro", html.replace("©", "&#169;"))
		self.assertIn(message_blocks.get_support_phone(), html)
		self.assertIn("/assets/portal/images/social/facebook.png", html)
		self.assertNotIn("icons8", html)

	def test_a_logo_on_the_email_account_does_not_replace_the_white_one(self):
		"""Frappe passes the account's logo with its own emails (password reset, new login account). A black one cannot
		be read on the dark green header."""
		account = frappe._dict(brand_logo="/files/Logo Landscape Black.png", footer=None)
		html = get_formatted_html(
			"Password Reset", "<p>Hello</p>", header=["Password Reset", "green"], email_account=account
		)
		self.assert_one_header_and_footer(html)
		self.assertNotIn("Black.png", html)

	def test_a_design_with_its_own_header_and_footer_gets_nothing_more(self):
		html = render(f'<img src="/files/Logo Landscape White.png"><p>Hello</p>{OLD_FOOTER}')
		self.assertNotIn("Professional Landscaping and Lawn Care", html)
		self.assertNotIn(CARD, html)
		self.assertEqual(count(html, FOOTERS), 1)

	def test_an_old_footer_in_a_quoted_reply_does_not_leave_the_new_part_bare(self):
		quoted = f'<blockquote><img src="/files/Logo%20Landscape%20White.png">{OLD_FOOTER}</blockquote>'
		html = render(f"<p>Thanks, see you then.</p>{quoted}")
		self.assertIn("Professional Landscaping and Lawn Care", html)
		self.assertEqual(html.count(CARD), 1)
		self.assertEqual(html.count('class="evergro-footer"'), 1)

	def test_the_frappe_slots_are_kept(self):
		html = get_formatted_html(
			"Subject", "<p>Hello</p>", print_html="<p>Printed part</p>", header="Heads up"
		)
		for part in ("Printed part", "Heads up", "<!--email_open_check-->", "<!--unsubscribe link here-->"):
			self.assertIn(part, html)

	def test_a_card_in_the_content_replaces_the_team_card(self):
		html = render("<p>Hello</p>" + email_shell.get_sender_card())
		self.assertEqual(html.count(CARD), 1)

	def test_a_quote_card_names_the_person_who_made_the_quote(self):
		staff = frappe.get_doc(
			{
				"doctype": "User",
				"email": "shell-sender@example.com",
				"first_name": "Ntando",
				"last_name": "Mazibuko",
				"send_welcome_email": 0,
				"roles": [{"role": "Sales User"}],
			}
		).insert(ignore_permissions=True)
		card = email_shell.get_sender_card(frappe._dict(owner=staff.name))
		for part in (">NM<", "Ntando Mazibuko", "Client Services | Evergro Landscapers"):
			self.assertIn(part, card)

	def test_a_company_without_a_website_gets_no_website_line(self):
		company = email_shell.get_company()
		website = frappe.db.get_value("Company", company, "website")
		frappe.db.set_value("Company", company, "website", "")
		frappe.clear_document_cache("Company", company)
		try:
			card = email_shell.get_sender_card()
		finally:
			frappe.db.set_value("Company", company, "website", website)
			frappe.clear_document_cache("Company", company)
		self.assertNotIn("<a ", card)

	def test_no_sent_via_erpnext_under_an_email(self):
		from portal.patches import hide_sent_via_footer

		hide_sent_via_footer.execute()
		self.assertNotIn("Sent via", render("<p>Hello</p>"))

	def test_the_preheader_comes_before_the_header(self):
		html = render(message_blocks.get_preheader("Your visit is done") + "<p>Hello</p>")
		self.assertEqual(html.count("Your visit is done"), 1)
		self.assertLess(html.index("Your visit is done"), html.index("Logo%20Landscape%20White.png"))


class TestSecondFooter(FrappeTestCase):
	def test_the_old_slogan_band_goes_and_the_words_stay(self):
		body = (
			"<table><tbody>\n<tr><td>Dear {{ customer }}</td></tr>\n"
			'<tr>\n<td style="background-color: #073b24;"><p>Your lawn, Our Passion</p><p>One Group</p></td>\n</tr>\n'
			"</tbody></table>"
		)
		name = "_Test Old Band"
		frappe.get_doc(
			{
				"doctype": "Email Template",
				"name": name,
				"subject": "Old",
				"use_html": 1,
				"response_html": body,
			}
		).insert()
		remove_second_email_footer.execute()
		remove_second_email_footer.execute()
		text = frappe.db.get_value("Email Template", name, "response_html")
		self.assertNotIn("Our Passion", text)
		self.assertNotIn("One Group", text)
		self.assertIn("Dear {{ customer }}", text)
		self.assertEqual((text.count("<tr>"), text.count("</tr>")), (1, 1))


class TestBlocks(FrappeTestCase):
	def test_every_block_escapes_its_input(self):
		bad = '<script>"x"</script>'
		blocks = [
			message_blocks.get_button(bad, bad),
			message_blocks.get_secondary_button(bad, bad),
			message_blocks.get_heading(bad),
			message_blocks.get_preheader(bad),
			message_blocks.get_summary_box([(bad, bad)]),
			message_blocks.get_steps([bad, [bad, bad]]),
			message_blocks.get_panel(bad, bad, bad, bad),
		]
		for block in blocks:
			self.assertNotIn("<script", block)
			self.assertIn("&lt;script", block)

	def test_the_blocks_work_from_a_message_body(self):
		body = (
			'{{ get_summary_box({"Total": "R1 250,00"}) }}{{ get_steps([["Set your password", "Once"]]) }}'
			'{{ get_panel("Tell a friend", "They get a free cut.", "Share", "https://example.com") }}'
		)
		html = frappe.render_template(body, {})
		for part in ("R1 250,00", "Set your password", "Tell a friend", 'href="https://example.com"'):
			self.assertIn(part, html)
