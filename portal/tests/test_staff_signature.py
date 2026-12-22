"""Staff email signatures (spec 068 Decision 4)."""

import frappe
from bs4 import BeautifulSoup
from frappe.email.email_body import get_formatted_html
from frappe.tests.utils import FrappeTestCase

from portal.patches import fill_staff_signatures
from portal.services import staff_signature

EMAIL = "signature-staff@example.com"


def make_user(email: str = EMAIL, **values):
	return frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": "Thandi",
			"last_name": "Mokoena",
			"send_welcome_email": 0,
			"roles": [{"role": "Sales User"}],
			**values,
		}
	).insert(ignore_permissions=True)


def get_signature(email: str = EMAIL) -> str:
	return frappe.db.get_value("User", email, "email_signature") or ""


def flatten_like_the_editor(signature: str) -> str:
	"""What the Desk's editor makes of it: the sign-off stays, every table becomes one without any styling."""
	soup = BeautifulSoup(signature, "html.parser")
	cells = "".join(
		f"<td>{text}</td>"
		for table in staff_signature.get_outer_tables(soup)
		for text in table.stripped_strings
	)
	return f"<p>Thank you,</p><table><tbody><tr>{cells}</tr></tbody></table>"


class TestStaffSignature(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")

	def tearDown(self):
		frappe.db.rollback()

	def test_a_new_staff_member_is_given_the_signature(self):
		make_user()
		signature = get_signature()
		for part in (
			">TM<",
			"Thandi Mokoena",
			"Client Services | Evergro Landscapers",
			"@evergrolandscapers",
		):
			self.assertIn(part, signature)
		self.assertIn("linear-gradient", signature)
		self.assertIn("http", BeautifulSoup(signature, "html.parser").find("img")["src"])

	def test_a_signature_with_content_is_never_written_over(self):
		user = make_user(email_signature="<p>My own words</p>")
		user.first_name = "Thandeka"
		user.save(ignore_permissions=True)
		fill_staff_signatures.execute()
		self.assertEqual(get_signature(), "<p>My own words</p>")

	def test_a_customer_login_gets_none(self):
		make_user(roles=[])
		self.assertFalse(get_signature())

	def test_the_name_is_escaped(self):
		make_user(last_name='O"Brien & <b>Sons</b>')
		self.assertNotIn("<b>", get_signature())

	def test_the_title_setting_is_used(self):
		frappe.db.set_single_value("Evergro Portal Settings", "staff_signature_title", "Lawn Care")
		make_user()
		self.assertIn("Lawn Care | Evergro Landscapers", get_signature())

	def test_the_patch_fills_empty_signatures_once(self):
		make_user()
		frappe.db.set_value("User", EMAIL, "email_signature", "<p><br></p>")
		fill_staff_signatures.execute()
		first = get_signature()
		self.assertIn("Thandi Mokoena", first)
		fill_staff_signatures.execute()
		self.assertEqual(get_signature(), first)

	def test_a_signed_email_has_one_footer(self):
		make_user()
		html = get_formatted_html("Subject", "<p>See you Tuesday.</p>" + get_signature())
		self.assertEqual(html.count("All rights reserved"), 1)
		self.assertEqual(html.count('class="evergro-sender-card"'), 1)

	def send_from_the_editor(self, content: str) -> str:
		return frappe.get_doc(
			{
				"doctype": "Communication",
				"communication_medium": "Email",
				"sent_or_received": "Sent",
				"sender": f"Thandi Mokoena <{EMAIL}>",
				"subject": "Your visit",
				"content": content,
			}
		)

	def test_the_signature_the_editor_broke_is_put_right(self):
		make_user()
		communication = self.send_from_the_editor(flatten_like_the_editor(get_signature()))
		staff_signature.restore_signature(communication)
		self.assertIn('class="evergro-sender-card"', communication.content)
		self.assertEqual(communication.content.count("Thank you,"), 1)
		self.assertEqual(communication.content.count("All rights reserved"), 1)

	def test_a_signature_changed_in_the_editor_is_left_as_typed(self):
		make_user()
		content = flatten_like_the_editor(get_signature()).replace("Mokoena", "M.")
		communication = self.send_from_the_editor(content)
		staff_signature.restore_signature(communication)
		self.assertEqual(communication.content, content)
