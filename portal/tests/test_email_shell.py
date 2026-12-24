"""The shell around every email (spec 068): one header and one footer, the sender card and the body blocks."""

from unittest.mock import patch

import frappe
from bs4 import BeautifulSoup
from frappe.email.email_body import get_formatted_html
from frappe.tests.utils import FrappeTestCase
from frappe.utils import now_datetime

from portal.patches import remove_second_email_footer
from portal.services import email_shell, message_blocks, shipped_records, staff_signature

# The second is the word the special offers email used as its header
HEADERS = ("Logo%20Landscape%20White.png", ">evergro</p>")
FOOTERS = ("All rights reserved",)
CARD = 'class="evergro-sender-card"'
OLD_FOOTER = '<p style="color:#8bc53f">@evergrolandscapers</p><p>All rights reserved.</p>'


def render(content: str) -> str:
	return get_formatted_html("Subject", content)


def get_part(html: str, css_class: str) -> str:
	return str(BeautifulSoup(html, "html.parser").find("table", class_=css_class))


def get_old_design(words: str) -> str:
	"""How production's own templates are built."""
	return f"""<table width="100%"><tbody><tr><td align="center" style="padding-top: 30px;">
	<table style="max-width: 600px;"><tbody>
	<tr><td style="background-color: #073b24; padding: 20px 40px;"><table><tr>
	<td><img src="/files/Logo%20Icon%20White.png"></td><td><img src="/files/Logo%20Landscape%20White.png"></td></tr></table></td></tr>
	<tr><td style="background-color: #073b24;"><p>Professional Landscaping and Lawn Care</p></td></tr>
	<tr><td style="background-color: #e5d403; height: 5px;">&nbsp;</td></tr>
	<tr><td style="padding: 35px 40px;">{words}</td></tr>
	<tr><td><div style="background-color: #f5f5f5; border-left: 4px solid #073b24;"><div>EL</div>
	<div>The Evergro Landscapers Team</div><div>Your Friendly Neighborhood Landscapers</div></div></td></tr>
	<tr><td style="background-color: #073B24;"><p>Evergro Landscapers</p><p>Professional Landscaping and Garden Maintenance</p>
	<p>@evergrolandscapers</p><p>All rights reserved.</p></td></tr>
	<tr><td style="background-color: #e5d403;">&nbsp;</td></tr></tbody></table></td></tr></tbody></table>"""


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

	def test_a_design_with_its_own_header_card_and_footer_gets_the_shells(self):
		"""Production's templates and frappe_paystack's emails: the same header and footer as every other email."""
		html = render(get_old_design("<p>Dear Sam</p>"))
		plain = render("<p>Dear Sam</p>")
		for css_class in ("evergro-header", "evergro-footer", "evergro-sender-card"):
			self.assertEqual(html.count(f'class="{css_class}"'), 1, css_class)
			self.assertEqual(get_part(html, css_class), get_part(plain, css_class))
		self.assert_one_header_and_footer(html)
		self.assertEqual(html.count("Logo%20Icon%20White.png"), 1)
		self.assertEqual(html.count("Dear Sam"), 1)
		for old in ("Garden Maintenance", "Neighborhood", "padding-top: 30px", "/files/Logo"):
			self.assertNotIn(old, html)

	def test_the_special_offer_has_the_header_and_footer_of_the_rest_and_its_way_out(self):
		(body,) = (
			row["response_html"]
			for row in shipped_records.get_rows("email_template.json")
			if row["name"] == "Evergro Campaign Offer"
		)
		html, plain = render(body), render("<p>Hi</p>")
		for css_class in ("evergro-header", "evergro-footer"):
			self.assertEqual(get_part(html, css_class), get_part(plain, css_class))
		self.assertIn('Reply "stop"', html)

	def test_a_signature_keeps_the_persons_card_and_takes_the_shells_footer(self):
		html = render("<p>Hello</p>" + staff_signature.build_signature("Ntando Mazibuko"))
		self.assertIn("Ntando Mazibuko", html)
		self.assertNotIn("The Evergro Landscapers team", html)
		self.assertEqual(html.count('class="evergro-footer"'), 1)
		self.assertEqual(get_part(html, "evergro-footer"), get_part(render("<p>Hi</p>"), "evergro-footer"))

	def test_a_message_that_names_the_company_keeps_every_word(self):
		words = "<table><tr><td>The Evergro Landscapers team, @evergrolandscapers</td></tr><tr><td>Last row</td></tr></table>"
		html = render(words)
		self.assertIn("Last row", html)
		self.assertIn("The Evergro Landscapers team, @evergrolandscapers", html)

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

	def test_a_date_amount_or_number_in_a_summary_box_stays_whole(self):
		values = ["SAL-QTN-2026-00042", "R12\u00a0345,67", "Wednesday 30 September 2027"]
		sentence = "We will message you the date"
		html = message_blocks.get_summary_box([("Value", value) for value in [*values, sentence]])
		cells = {cell.get_text(): cell["style"] for cell in BeautifulSoup(html, "html.parser").find_all("td")}
		for value in values:
			self.assertIn("white-space:nowrap", cells[value])
		self.assertNotIn("nowrap", cells[sentence])
		# The label gives way instead, between its words
		self.assertNotIn("nowrap", cells["Value"])
		self.assertIn("word-break:normal", cells["Value"])

	def test_a_day_number_or_the_office_number_in_a_message_stays_whole(self):
		content = (
			"<p>Invoice number: <strong>ACC-SINV-2026-00042</strong>, due Wednesday 30 December. "
			'WhatsApp <a href="https://example.com/SAL-QTN-2026-00042">us</a> on 082 925 4447.</p>'
		)
		with patch.object(email_shell, "get_support_phone", return_value="082 925 4447"):
			shell = email_shell.get_email_shell(content)
		for whole in ("ACC-SINV-2026-00042", "Wednesday 30 December", "082 925 4447"):
			self.assertIn(f'<span style="white-space:nowrap">{whole}</span>', shell["content"])
		self.assertIn('href="https://example.com/SAL-QTN-2026-00042"', shell["content"])
