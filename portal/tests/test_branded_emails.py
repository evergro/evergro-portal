"""The wording of spec 068: the update patch, the on-hold words, the quote kinds and the welcome's sentence."""

from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.patches import send_branded_messages
from portal.services import message_blocks, quote_link, shipped_records, welcome_email

SETTINGS = "Evergro Portal Settings"


def get_row(name: str) -> dict:
	rows = [row for file in shipped_records.FILES for row in shipped_records.get_rows(file)]
	return next(row for row in rows if row["name"] == name)


class TestUpdatePatch(FrappeTestCase):
	def put_back(self, doctype: str, name: str, original: dict) -> None:
		frappe.db.set_value(doctype, name, original)

	def get_record(self, doctype: str, name: str, field: str):
		return frappe.db.get_value(doctype, name, ["subject", field, "enabled"], as_dict=True)

	def test_every_shipped_text_moves_to_the_new_one_and_the_switch_stays(self):
		versions = send_branded_messages.get_shipped_versions()
		for original in versions[("Notification", "Quote Follow-up Day 1")]:
			self.put_back("Notification", "Quote Follow-up Day 1", original)
			frappe.db.set_value("Notification", "Quote Follow-up Day 1", "enabled", 1)
			send_branded_messages.execute()
			send_branded_messages.execute()
			record = self.get_record("Notification", "Quote Follow-up Day 1", "message")
			self.assertEqual(record.message, get_row("Quote Follow-up Day 1")["message"])
			self.assertEqual(record.enabled, 1)

	def test_a_record_staff_edited_is_left_alone(self):
		frappe.db.set_value("Email Template", "Portal Invite", "response_html", "<p>Our own words</p>")
		send_branded_messages.execute()
		self.assertEqual(
			frappe.db.get_value("Email Template", "Portal Invite", "response_html"), "<p>Our own words</p>"
		)


class TestServicePausedWords(FrappeTestCase):
	def render(self, title: str) -> tuple[str, str]:
		row = get_row("Service Paused")
		doc = frappe.get_doc(
			{
				"doctype": "Notification Log",
				"subject": title,
				"email_content": "Body.",
				"creation": "2026-12-22",
			}
		)
		context = {"doc": doc}
		return frappe.render_template(row["subject"], context), frappe.render_template(
			row["message"], context
		)

	def test_a_hold_says_visits_are_on_hold(self):
		subject, message = self.render("Visits on hold")
		self.assertIn("visits on hold", subject)
		self.assertIn("Your visits are on hold", message)
		self.assertIn("back on the schedule", message)

	def test_without_a_hold_nothing_speaks_of_one(self):
		subject, message = self.render("Payment overdue")
		for text in (subject, message):
			self.assertNotIn("on hold", text)
			self.assertNotIn("schedule", text)
		self.assertIn("Your payment is overdue", message)

	def test_the_send_by_hand_words_work_while_the_hold_setting_does_not_exist(self):
		template = frappe.get_doc("Email Template", "Service Paused (send by hand)")
		with patch.object(frappe.db, "get_singles_dict", return_value=frappe._dict()):
			email = template.get_formatted_email(
				{"name": "INV-1", "customer": "Nobody", "customer_name": "Sam", "due_date": "2026-12-01"}
			)
		self.assertIn("payment overdue", email["subject"])
		self.assertNotIn("on hold", email["message"])

	def test_a_hold_needs_the_switch_and_the_tag(self):
		settings = frappe._dict(hold_visits_when_overdue="1")
		with patch.object(frappe.db, "get_singles_dict", return_value=settings):
			with patch("frappe_paystack.utils.service_pause.is_service_paused", return_value=True):
				self.assertTrue(message_blocks.is_visit_hold_on("Someone"))
			with patch("frappe_paystack.utils.service_pause.is_service_paused", return_value=False):
				self.assertFalse(message_blocks.is_visit_hold_on("Someone"))


class TestQuoteKind(FrappeTestCase):
	def get_kind(self, is_package: bool, is_upgrade: bool) -> str:
		quotation = SimpleNamespace(items=[SimpleNamespace(item_code="Anything")])
		with (
			patch.object(quote_link.frappe, "get_doc", return_value=quotation),
			patch.object(quote_link.offer_subscription, "is_package", return_value=is_package),
			patch.object(quote_link, "is_upgrade", return_value=is_upgrade),
		):
			return quote_link.get_quote_kind("QTN-1")

	def test_the_three_kinds(self):
		self.assertEqual(self.get_kind(False, False), "once")
		self.assertEqual(self.get_kind(True, False), "plan")
		self.assertEqual(self.get_kind(True, True), "upgrade")


class TestWelcomeWhatsApp(FrappeTestCase):
	def get_text(self, day: int) -> str:
		with (
			patch.object(welcome_email.billing_day, "get_billing_day", return_value=day),
			patch.object(welcome_email, "get_first_visit_text", return_value="Your first visit is booked"),
		):
			return welcome_email.get_whatsapp_text("Someone")

	def test_the_billing_day_is_left_out_when_there_is_none(self):
		self.assertEqual(self.get_text(None), "Your first visit is booked.")
		self.assertIn("billed on the", self.get_text(15))


class TestSendByHandTemplates(FrappeTestCase):
	def test_they_hold_nothing_the_desk_editor_would_break(self):
		"""The Email dialog's editor shows hidden text and breaks tables, and the sender's signature brings the card."""
		rows = [
			row
			for row in shipped_records.get_rows("email_template.json")
			if row["name"].endswith("(send by hand)")
		]
		self.assertEqual(len(rows), 6)
		for row in rows:
			for block in (
				"get_preheader",
				"get_button(",
				"get_summary_box",
				"get_steps",
				"get_panel",
				"get_sender_card",
			):
				self.assertNotIn(block, row["response_html"], row["name"])

	def test_a_line_without_a_value_is_left_out(self):
		lines = message_blocks.get_summary_lines([("Invoice", "INV-1"), ("Address", None)])
		self.assertIn("Invoice: <strong>INV-1</strong>", lines)
		self.assertNotIn("Address", lines)
