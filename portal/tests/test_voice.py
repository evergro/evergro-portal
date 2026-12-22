"""The voice of every customer message the portal ships (spec 066): banned words, subjects and the update patches."""

import re

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.patches import rewrite_messages_in_one_voice as patch
from portal.services import shipped_records
from portal.services.whatsapp import wording

BANNED = (
	"cancel any time",
	"dear ",
	"garden",
	"fortnightly",
	"prompt settlement",
	"transform your space",
	"warm regards",
	"neighborhood",
	"valued customer",
)
# What a subject may use as the reference a customer can see: a quote, invoice or receipt number, or a date
REFERENCES = (
	"doc.name",
	"{{ name }}",
	"prevdoc_docname",
	"get_date_text",
	"{{ start_date }}",
	"doc.document_name",
)
SUBJECT_ONLY_ROWS = ("Security Line Sensitive", "Security Line Standard")


def get_rows() -> list[dict]:
	return [row for file in shipped_records.FILES for row in shipped_records.get_rows(file)]


def get_body(row: dict) -> str:
	return row.get("message") or row.get("response_html") or ""


class TestShippedVoice(FrappeTestCase):
	def test_no_customer_text_holds_a_banned_phrase(self):
		texts = [(row["name"], row["subject"] + " " + get_body(row)) for row in get_rows()]
		for message in wording.get_messages():
			buttons = " ".join(button.label for button in message.buttons)
			texts.append(
				(f"WhatsApp {message.name}", f"{message.header} {message.body} {buttons} {message.footer}")
			)
		for name, text in texts:
			for phrase in BANNED:
				self.assertNotIn(phrase, text.lower(), f"{name}: {phrase}")

	def test_every_email_subject_names_the_company_and_carries_a_reference(self):
		for row in get_rows():
			if row["name"] in SUBJECT_ONLY_ROWS:
				continue
			subject = row["subject"]
			self.assertIn("Evergro Landscapers", subject, row["name"])
			if row["name"] in NO_REFERENCE:
				continue
			self.assertTrue(any(token in subject for token in REFERENCES), f"{row['name']}: {subject}")

	def test_email_text_is_plain_ascii(self):
		"""The campaign offer keeps its own design and words; every other email has straight quotes and no dashes."""
		for row in get_rows():
			if row["name"] != "Evergro Campaign Offer":
				self.assertTrue((row["subject"] + get_body(row)).isascii(), row["name"])

	def test_every_email_with_something_to_press_has_one_main_button(self):
		for row in get_rows():
			if row["name"] in (*SUBJECT_ONLY_ROWS, "Evergro Campaign Offer"):
				continue
			buttons = get_body(row).count("get_button(") + get_body(row).count("get_button_by_hand(")
			self.assertEqual(buttons, 1, row["name"])

	def test_a_whatsapp_body_never_starts_or_ends_with_a_variable(self):
		for message in wording.get_messages():
			self.assertFalse(message.body.startswith("{{"), message.name)
			self.assertFalse(message.body.endswith("}}"), message.name)
			# Meta refuses a longer body
			self.assertLessEqual(len(message.body), 1024, message.name)

	def test_money_is_written_by_the_helper_not_from_a_raw_value(self):
		for row in get_rows():
			self.assertIsNone(re.search(r"R\{\{|get_formatted\('grand_total'\)", get_body(row)), row["name"])


# Messages about no document the customer can see yet, or a person's own login
NO_REFERENCE = ("Portal Invite", "Welcome", "Evergro Campaign Offer", "Area Opened", "Reset your password")


class TestCustomerPageVoice(FrappeTestCase):
	def test_the_login_and_error_pages_say_yard(self):
		"""The pages a customer lands on by themselves. The marketing pages are not covered."""
		for name in ("login.html", "404.html", "404.py", "gone.html"):
			with open(frappe.get_app_path("portal", "www", name)) as page:
				self.assertNotIn("garden", page.read().lower(), name)


class TestUpdatePatch(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.originals = patch.get_originals()

	def put_back_the_old_text(self, doctype: str, name: str) -> None:
		original = self.originals[doctype][name]
		field = patch.BODY_FIELDS[doctype]
		frappe.db.set_value(doctype, name, {"subject": original["subject"], field: original[field]})

	def test_an_unedited_record_moves_to_the_new_voice_and_a_second_run_changes_nothing(self):
		self.put_back_the_old_text("Notification", "Quote Sent")
		patch.execute()
		row = next(row for row in get_rows() if row["name"] == "Quote Sent")
		self.assertEqual(frappe.db.get_value("Notification", "Quote Sent", "subject"), row["subject"])
		self.assertEqual(frappe.db.get_value("Notification", "Quote Sent", "message"), row["message"])
		patch.execute()
		self.assertEqual(frappe.db.get_value("Notification", "Quote Sent", "message"), row["message"])

	def test_a_record_staff_edited_is_never_overwritten(self):
		self.put_back_the_old_text("Email Template", "Welcome")
		edited = "<p>Our own words. Cancel any time.</p>"
		frappe.db.set_value("Email Template", "Welcome", "response_html", edited)
		patch.execute()
		self.assertEqual(frappe.db.get_value("Email Template", "Welcome", "response_html"), edited)

	def test_the_plan_cancelled_notification_goes_only_when_unedited(self):
		if not frappe.db.exists("Notification", "Plan Cancelled"):
			return
		self.put_back_the_old_text("Notification", "Plan Cancelled")
		patch.execute()
		self.assertFalse(frappe.db.exists("Notification", "Plan Cancelled"))
