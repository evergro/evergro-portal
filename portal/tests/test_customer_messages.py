"""The shared parts of customer messages and the Notifications that use them (spec 061, Decisions 34 to 38)."""

import json

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate

from portal.patches import rewrite_messages_in_one_voice
from portal.services import customer_notifications, message_blocks, shipped_records, welcome_email
from portal.tests.test_quote_follow_up import make_quotation
from portal.tests.utils import make_customer_with_login

SETTINGS = "Evergro Portal Settings"
EMAIL = "messages-customer@example.com"
# The only emails that keep a PDF: the sent and the accepted quote (invoice and receipt are in frappe_paystack)
PDF_NOTIFICATIONS = ("Quote Sent", "Quote Accepted")
SENSITIVE = ("Card Saved", "Password Changed", "New Login")
STANDARD = ("Plan Changed", "Billing Day Changed", "Visit Day Changed")
SECURITY_START = {"sensitive": "Wasn't you?", "standard": "If this wasn't you"}


def get_fixture_rows() -> list[dict]:
	with open(frappe.get_app_path("portal", "records", "notification.json")) as file:
		return json.load(file)


def switch(name: str, enabled: int) -> None:
	frappe.db.set_value("Notification", name, "enabled", enabled)
	frappe.cache.delete_key("notifications")


def get_message(name: str) -> str:
	return frappe.db.get_value("Notification", name, "message")


class TestSecurityLine(FrappeTestCase):
	def setUp(self):
		frappe.db.set_single_value(
			SETTINGS, {"support_phone": "082 111 2222", "portal_url": "https://example.com/portal"}
		)

	def test_the_sensitive_line_has_an_action_and_the_number_from_settings(self):
		line = message_blocks.get_security_line("sensitive")
		self.assertIn("Wasn't you?", line)
		self.assertIn("Reset your password</a> now", line)
		self.assertIn("/login?forgot=1", line)
		self.assertIn("082 111 2222", line)

	def test_the_standard_line_is_short_and_has_no_number(self):
		line = message_blocks.get_security_line("standard")
		self.assertIn(
			"If this wasn't you, or you did not expect it, change your password and contact us straight away.",
			line,
		)
		self.assertNotIn("082", line)

	def test_an_unknown_tier_fails_loudly(self):
		self.assertRaises(frappe.ValidationError, message_blocks.get_security_line, "loud")

	def test_the_number_falls_back_to_the_company_not_to_a_written_number(self):
		frappe.db.set_single_value(SETTINGS, "support_phone", "")
		company = frappe.db.get_single_value("Global Defaults", "default_company")
		frappe.db.set_value("Company", company, "phone_no", "011 000 9999")
		self.assertEqual(message_blocks.get_support_phone(), "011 000 9999")


class TestMessageFixtures(FrappeTestCase):
	def test_every_notification_ships_off_except_the_one_already_on(self):
		for row in get_fixture_rows():
			expected = 1 if row["name"] == "Pre-pay Discount Lapsed" else 0
			self.assertEqual(row["enabled"], expected, row["name"])

	def test_names_are_plain_title_case_english(self):
		for row in get_fixture_rows():
			self.assertRegex(row["name"], r"^[A-Z][A-Za-z\- ]+(\d)?$", row["name"])

	def test_only_the_quote_emails_attach_a_pdf(self):
		for row in get_fixture_rows():
			self.assertEqual(row["attach_print"], int(row["name"] in PDF_NOTIFICATIONS), row["name"])

	def test_sensitive_messages_carry_the_long_line_and_account_changes_the_short_one(self):
		for name in SENSITIVE:
			self.assertIn('get_security_line("sensitive")', get_message(name), name)
		for name in STANDARD:
			self.assertIn('get_security_line("standard")', get_message(name), name)

	def test_every_message_has_one_button(self):
		for row in get_fixture_rows():
			self.assertEqual(row["message"].count("get_button("), 1, row["name"])

	def test_no_message_has_an_emoji_or_a_written_phone_number(self):
		for row in get_fixture_rows():
			self.assertTrue(row["message"].isascii(), row["name"])
			self.assertNotRegex(row["message"], r"\b0\d{2} ?\d{3} ?\d{4}\b", row["name"])


class TestMessagesRender(FrappeTestCase):
	"""Each fixture renders with a sample document and says what it should."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login(EMAIL, "Messages Customer")
		frappe.db.set_single_value(
			SETTINGS, {"support_phone": "082 111 2222", "portal_url": "https://example.com/portal"}
		)

	def get_sample(self, row: dict):
		doctype = row["document_type"]
		if doctype == "Notification Log":
			kind = row["condition"].split('"')[1]
			return frappe.get_doc(
				{
					"doctype": doctype,
					"for_user": EMAIL,
					"type": kind,
					"subject": "Subject",
					"email_content": "Sample sentence for the message.",
					"link": "/portal/account/payments",
					"custom_email_to": EMAIL,
				}
			)
		if doctype == "Quotation":
			return make_quotation(self.customer, 3)
		if doctype == "Lead":
			return frappe.get_doc(
				{
					"doctype": doctype,
					"name": "LD-SAMPLE",
					"first_name": "Sam",
					"email_id": "sam@example.com",
				}
			)
		if doctype == "Sales Order":
			quotation = make_quotation(self.customer, 3)
			return frappe.get_doc(
				{
					"doctype": doctype,
					"customer_name": "Messages Customer",
					"grand_total": 450,
					"items": [{"prevdoc_docname": quotation.name}],
				}
			)
		return frappe.get_doc(
			{"doctype": doctype, "first_name": "Sam", "email": "sam@example.com", "enabled": 1}
		)

	def test_each_fixture_renders_with_a_sample_document(self):
		for row in get_fixture_rows():
			doc = self.get_sample(row)
			context = {"doc": doc}
			subject = frappe.render_template(row["subject"], context, restrict_globals=True)
			message = frappe.render_template(row["message"], context, restrict_globals=True)
			self.assertTrue(subject.strip(), row["name"])
			self.assertIn("<a href=", message, row["name"])
			self.assertIn("Evergro Landscapers", subject, row["name"])
			for tier, start in SECURITY_START.items():
				expects = f'get_security_line("{tier}")' in row["message"]
				self.assertEqual(start in message, expects, f"{row['name']} {tier}")

	def test_the_waitlist_message_counts_neighbours_with_the_setting(self):
		frappe.db.set_single_value(SETTINGS, "waitlist_demand_threshold", 8)
		row = next(row for row in get_fixture_rows() if row["name"] == "Waitlist Joined")
		message = frappe.render_template(row["message"], {"doc": self.get_sample(row)}, restrict_globals=True)
		self.assertIn("1 of 8", message)

	def test_the_welcome_template_renders_with_every_value(self):
		rewrite_messages_in_one_voice.execute()
		template = frappe.get_doc("Email Template", "Welcome")
		html = template.get_formatted_response(
			{
				"first_name": "Sam",
				"link": "https://example.com/reset",
				"first_visit": "Your first visit is on Monday 4 January",
				"place": "yard",
				"referral_link": "https://example.com/refer/SAM123",
				"referral_percent": 10,
				"billing_day": "15th",
				"first_visit_date": "Monday 4 January",
				"referral_cap": 50,
			}
		)
		for text in (
			"first visit",
			"Monday 4 January",
			"in advance, on the 15th",
			"stop your plan",
			"10%",
			"up to 50%",
			"/refer/SAM123",
		):
			self.assertIn(text.lower(), html.lower())
		self.assertNotIn("this wasn't you", html.lower())


class TestNotificationsSendCommunications(FrappeTestCase):
	"""A Notification on a Notification Log makes a Communication on the Customer, and obeys the customer's switch."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login(EMAIL, "Messages Customer")

	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Communication", {"reference_doctype": "Customer", "reference_name": self.customer})
		frappe.db.delete("Notification Log", {"for_user": EMAIL})
		switch("Plan Changed", 1)
		frappe.db.set_single_value(
			SETTINGS, {"support_phone": "082 111 2222", "portal_url": "https://example.com/portal"}
		)
		self.set_invoices_switch(1)

	def tearDown(self):
		switch("Plan Changed", 0)

	def set_invoices_switch(self, value: int) -> None:
		from portal.services import notifications

		notifications.get_or_create_row(self.customer, "Email")
		frappe.db.set_value("Customer Notification Setting", f"{self.customer}-Email", "invoices", value)

	def notify_plan_changed(self):
		customer_notifications.notify(
			self.customer,
			"Plan Changed",
			"Plan changed",
			"Your plan is now R500 a month.",
			"/portal/account/properties",
			("Customer", self.customer),
			is_once=False,
		)

	def get_communications(self) -> list:
		return frappe.get_all(
			"Communication",
			filters={
				"reference_doctype": "Customer",
				"reference_name": self.customer,
				"subject": ("like", "Evergro Landscapers: your plan has changed,%"),
			},
			fields=["name", "content", "communication_type"],
			order_by="creation desc",
		)

	def test_the_email_is_a_communication_on_the_customer_with_button_and_security_line(self):
		self.notify_plan_changed()
		(communication,) = self.get_communications()
		self.assertIn("Your plan is now R500 a month.", communication.content)
		self.assertIn("://", communication.content)
		self.assertIn("/portal/account/properties", communication.content)
		self.assertIn("If this wasn't you", communication.content)

	def test_it_carries_no_attachment(self):
		self.notify_plan_changed()
		(communication,) = self.get_communications()
		self.assertFalse(
			frappe.db.exists(
				"File", {"attached_to_doctype": "Communication", "attached_to_name": communication.name}
			)
		)

	def test_a_customer_who_switched_the_kind_off_gets_no_email_but_still_the_bell(self):
		self.set_invoices_switch(0)
		self.notify_plan_changed()
		self.assertEqual(self.get_communications(), [])
		self.assertTrue(frappe.db.exists("Notification Log", {"for_user": EMAIL, "type": "Plan Changed"}))

	def test_a_switched_off_notification_sends_nothing(self):
		switch("Plan Changed", 0)
		self.notify_plan_changed()
		self.assertEqual(self.get_communications(), [])

	def test_the_card_notice_is_sent_even_when_the_customer_switched_invoices_off(self):
		switch("Card Saved", 1)
		self.set_invoices_switch(0)
		customer_notifications.notify(
			self.customer,
			"Card Saved",
			"Card saved",
			"Your Visa ending 4081 is saved.",
			"/portal/account/payments",
			("Customer", self.customer),
		)
		switch("Card Saved", 0)
		communications = frappe.get_all(
			"Communication",
			filters={
				"reference_doctype": "Customer",
				"reference_name": self.customer,
				"subject": ("like", "Evergro Landscapers: your card is saved,%"),
			},
			pluck="content",
		)
		self.assertEqual(len(communications), 1)
		self.assertIn("Wasn't you?", communications[0])
		self.assertIn("082 111 2222", communications[0])


class TestWelcomeEmail(FrappeTestCase):
	def test_it_is_a_communication_on_the_customer_without_the_set_password_link(self):
		customer = make_customer_with_login("welcome-customer@example.com", "Welcome Customer")
		user = frappe.get_doc("User", "welcome-customer@example.com")
		welcome_email.send_welcome(user, customer)
		(communication,) = frappe.get_all(
			"Communication",
			filters={
				"reference_doctype": "Customer",
				"reference_name": customer,
				"subject": "Welcome to Evergro Landscapers",
			},
			pluck="content",
		)
		self.assertIn("Welcome to Evergro", communication)
		self.assertNotIn("key=", communication)
		self.assertIn("/refer/", communication)
		self.assertNotIn(".pdf", communication.lower())
		self.assertFalse(
			frappe.db.exists(
				"File", {"attached_to_doctype": "Communication", "attached_to_name": communication}
			)
		)


class TestMethodAndValueTriggers(FrappeTestCase):
	"""The words come from Notifications, and the code only says when: a method name or a saved value."""

	def setUp(self):
		frappe.set_user("Administrator")

	def tearDown(self):
		for name in ("Password Changed", "Waitlist Joined", "Quote Accepted"):
			switch(name, 0)

	def get_sent(self, reference_doctype: str, reference_name: str, subject: tuple) -> list:
		return frappe.get_all(
			"Communication",
			filters={
				"reference_doctype": reference_doctype,
				"reference_name": reference_name,
				"subject": subject,
			},
			pluck="content",
		)

	def test_changing_the_password_sends_the_sensitive_notice(self):
		email = "pw-notice@example.com"
		make_customer_with_login(email, "Pw Notice")
		switch("Password Changed", 1)
		frappe.get_doc("User", email).run_method("portal_password_changed")
		(content,) = self.get_sent(
			"User", email, ("like", "Evergro Landscapers: your portal password was changed,%")
		)
		self.assertIn("Wasn't you?", content)

	def test_a_joined_lead_gets_the_waitlist_email_from_its_method(self):
		from portal.services import lead_messages, lead_party

		lead = frappe.get_doc(
			{
				"doctype": "Lead",
				"first_name": "Wait",
				"last_name": "Lister",
				"email_id": "wait-lister@example.com",
			}
		).insert(ignore_permissions=True)
		switch("Waitlist Joined", 1)
		self.assertTrue(lead_party.set_waitlist_status(lead.name))
		self.assertFalse(lead_party.set_waitlist_status(lead.name))
		lead_messages.send_waitlist_joined(lead.name)
		self.assertEqual(
			len(self.get_sent("Lead", lead.name, ("like", "Evergro Landscapers: you are on our waitlist,%"))),
			1,
		)
		frappe.delete_doc("Lead", lead.name, ignore_permissions=True, force=True)

	def test_an_accepted_quote_sends_with_its_pdf(self):
		customer = make_customer_with_login("accepted-quote@example.com", "Accepted Quote")
		quotation = make_quotation(customer, 1)
		switch("Quote Accepted", 1)
		frappe.get_doc("Quotation", quotation.name).run_method("portal_quote_accepted")
		(communication,) = frappe.get_all(
			"Communication",
			filters={"reference_doctype": "Quotation", "reference_name": quotation.name},
			pluck="name",
		)
		self.assertTrue(
			frappe.db.exists(
				"File", {"attached_to_doctype": "Communication", "attached_to_name": communication}
			)
			or frappe.db.exists("Email Queue", {"communication": communication})
		)


class TestStaffEmailTemplates(FrappeTestCase):
	def test_every_send_by_hand_template_renders_from_the_documents_fields(self):
		"""The Email dialog renders a template with the document's fields, not with `doc` (owner, 2026-12-21)."""
		fields = {
			"name": "ACC-TEST-0001",
			"doctype": "Sales Invoice",
			"customer_name": "Test Customer",
			"party_name": "Test Customer",
			"grand_total": 800,
			"outstanding_amount": 800,
			"paid_amount": 800,
			"currency": "ZAR",
			"paid_to_account_currency": "ZAR",
			"due_date": nowdate(),
		}
		customer = make_customer_with_login("staff-template@example.com", "Staff Template")
		fields["name"] = make_quotation(customer, 1).name
		shipped_records.make_missing_records()
		names = frappe.get_all("Email Template", filters={"name": ["like", "%(send by hand)"]}, pluck="name")
		ours = [
			row["name"]
			for row in shipped_records.get_rows("email_template.json")
			if "(send by hand)" in row["name"]
		]
		self.assertEqual(len(ours), 6)
		self.assertTrue(set(ours) <= set(names))
		for name in ours:
			email = frappe.get_doc("Email Template", name).get_formatted_email(dict(fields))
			self.assertNotIn("{{", email["subject"] + email["message"])
			# The greeting uses the first word of the document's name
			self.assertIn("Hi Test,", email["message"], name)
