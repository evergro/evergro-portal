import json

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.services.quote_follow_up import (
	assign_follow_ups,
	get_due_follow_ups,
	remember_switches,
	restore_switches,
)
from portal.tests.utils import make_customer_with_login

SETTINGS = "Evergro Portal Settings"
AGENT = "quote-agent@example.com"
CUSTOMER_EMAIL = "quote-customer@example.com"
FOLLOW_UPS = [f"Quote Follow-up Day {day}" for day in (1, 3, 7)]


def switch_follow_ups(enabled: int) -> None:
	for name in FOLLOW_UPS:
		frappe.db.set_value("Notification", name, "enabled", enabled)


def make_item() -> str:
	if not frappe.db.exists("Item", "Quote Follow-up Test Item"):
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "Quote Follow-up Test Item",
				"item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
				"stock_uom": "Nos",
				"is_stock_item": 0,
			}
		).insert()
	return "Quote Follow-up Test Item"


def make_quotation(customer: str, age_in_days: int):
	doc = frappe.get_doc(
		{
			"doctype": "Quotation",
			"quotation_to": "Customer",
			"party_name": customer,
			"company": frappe.db.get_single_value("Global Defaults", "default_company"),
			"transaction_date": add_days(nowdate(), -age_in_days),
			"valid_till": add_days(nowdate(), 30),
			"contact_email": CUSTOMER_EMAIL,
			"items": [{"item_code": make_item(), "qty": 1, "rate": 450}],
		}
	).insert(ignore_permissions=True)
	doc.submit()
	return doc


class TestQuoteFollowUp(FrappeTestCase):
	def setUp(self):
		self.customer = make_customer_with_login(CUSTOMER_EMAIL, "Quote Follow-up Customer")
		self.agent = AGENT
		if not frappe.db.exists("User", AGENT):
			frappe.get_doc(
				{"doctype": "User", "email": AGENT, "first_name": "Agent", "send_welcome_email": 0}
			).insert(ignore_permissions=True)
		frappe.db.set_single_value(SETTINGS, "quote_follow_up_agent", AGENT)
		# They ship off (spec 045); these tests are about what they send once staff switch them on
		switch_follow_ups(1)

	def tearDown(self):
		switch_follow_ups(0)

	def due_names(self) -> set:
		return {quotation.name for quotation, _day in get_due_follow_ups()}

	def test_three_notifications_ship_with_the_app(self):
		days = frappe.get_all(
			"Notification",
			filters={"name": ("like", "Quote Follow-up Day%"), "event": "Days After"},
			pluck="days_in_advance",
		)
		self.assertEqual(sorted(days), [1, 3, 7])

	def test_they_ship_switched_off(self):
		"""The owner switched them off on 2026-12-04; a migrate imports the fixture with force, so it must say off."""
		path = frappe.get_app_path("portal", "fixtures", "notification.json")
		with open(path) as file:
			rows = [row for row in json.load(file) if row["name"] in FOLLOW_UPS]
		self.assertEqual([row["enabled"] for row in rows], [0, 0, 0])

	def test_a_migrate_keeps_the_switch_staff_turned_on(self):
		switch_follow_ups(0)
		frappe.db.set_value("Notification", "Quote Follow-up Day 3", "enabled", 1)
		remember_switches()
		# What the fixture import does: every one back to the file's value
		switch_follow_ups(0)
		restore_switches()
		enabled = [frappe.db.get_value("Notification", name, "enabled") for name in FOLLOW_UPS]
		self.assertEqual(enabled, [0, 1, 0])

	def test_switched_off_follow_ups_give_no_todo(self):
		switch_follow_ups(0)
		make_quotation(self.customer, 3)
		self.assertEqual(get_due_follow_ups(), [])

	def test_open_quotes_are_due_on_days_1_3_and_7_only(self):
		due = {age: make_quotation(self.customer, age).name for age in (0, 1, 3, 7, 8)}
		names = self.due_names()
		for age in (1, 3, 7):
			self.assertIn(due[age], names)
		for age in (0, 8):
			self.assertNotIn(due[age], names)

	def test_ordered_lost_and_expired_quotes_are_not_due(self):
		for status in ("Ordered", "Lost", "Expired"):
			quotation = make_quotation(self.customer, 7)
			frappe.db.set_value("Quotation", quotation.name, "status", status)
			self.assertNotIn(quotation.name, self.due_names(), status)

	def test_a_draft_quote_is_not_due(self):
		quotation = make_quotation(self.customer, 7)
		frappe.db.set_value("Quotation", quotation.name, {"docstatus": 0, "status": "Draft"})
		self.assertNotIn(quotation.name, self.due_names())

	def test_agent_gets_one_todo_and_a_second_run_adds_none(self):
		quotation = make_quotation(self.customer, 3)
		assign_follow_ups()
		assign_follow_ups()
		todos = frappe.get_all(
			"ToDo", {"reference_type": "Quotation", "reference_name": quotation.name}, ["allocated_to"]
		)
		self.assertEqual([todo.allocated_to for todo in todos], [AGENT])

	def make_user(self, email: str) -> str:
		if not frappe.db.exists("User", email):
			frappe.get_doc(
				{"doctype": "User", "email": email, "first_name": "Other", "send_welcome_email": 0}
			).insert(ignore_permissions=True)
		return email

	def todo_owners(self, quotation: str) -> list:
		return frappe.get_all(
			"ToDo",
			{"reference_type": "Quotation", "reference_name": quotation, "description": ("like", "Phone %")},
			pluck="allocated_to",
		)

	def test_the_agent_who_made_the_quote_gets_the_follow_up(self):
		maker = self.make_user("quote-maker@example.com")
		quotation = make_quotation(self.customer, 3)
		frappe.db.set_value("Quotation", quotation.name, "owner", maker)
		assign_follow_ups()
		self.assertEqual(self.todo_owners(quotation.name), [maker])

	def test_an_assigned_quote_goes_to_the_assignee_not_the_maker(self):
		maker = self.make_user("quote-maker@example.com")
		assignee = self.make_user("quote-assignee@example.com")
		quotation = make_quotation(self.customer, 3)
		frappe.db.set_value("Quotation", quotation.name, "owner", maker)
		frappe.get_doc(
			{
				"doctype": "ToDo",
				"allocated_to": assignee,
				"reference_type": "Quotation",
				"reference_name": quotation.name,
				"description": "Look after this quote",
			}
		).insert(ignore_permissions=True)
		assign_follow_ups()
		self.assertEqual(self.todo_owners(quotation.name), [assignee])

	def test_a_portal_quote_falls_back_to_the_setting(self):
		quotation = make_quotation(self.customer, 3)
		self.assertEqual(quotation.owner, "Administrator")
		assign_follow_ups()
		self.assertEqual(self.todo_owners(quotation.name), [AGENT])

	def test_no_agent_makes_no_todo_and_logs_an_error(self):
		frappe.db.set_single_value(SETTINGS, "quote_follow_up_agent", None)
		quotation = make_quotation(self.customer, 7)
		assign_follow_ups()
		self.assertFalse(frappe.db.exists("ToDo", {"reference_name": quotation.name}))
		self.assertTrue(frappe.db.exists("Error Log", {"method": "Quote follow-up has no agent"}))

	def test_each_email_names_the_quote_and_the_contact_details(self):
		company = frappe.db.get_single_value("Global Defaults", "default_company")
		frappe.db.set_value(
			"Company", company, {"phone_no": "082 000 1111", "custom_whatsapp": "27820002222"}
		)
		quotation = make_quotation(self.customer, 3)
		for day in (1, 3, 7):
			notification = frappe.get_doc("Notification", f"Quote Follow-up Day {day}")
			message = frappe.render_template(
				notification.message, {"doc": quotation, "alert": notification}, restrict_globals=True
			)
			for text in (quotation.name, "Quote Follow-up Customer"):
				self.assertIn(text, message)
			# The link opens the quote page with the quote's own share key (spec 035)
			key = frappe.db.get_value("Document Share Key", {"reference_docname": quotation.name}, "key")
			self.assertIn(f"/quote/{quotation.name}?key={key}", message)
			self.assertEqual(notification.recipients[0].receiver_by_document_field, "contact_email")
			# A reminder carries no PDF (spec 061 Decision 35)
			self.assertEqual(notification.attach_print, 0)

	def test_emails_have_no_colour_block_for_dark_mode_to_recolour(self):
		for day in (1, 3, 7):
			message = frappe.db.get_value("Notification", f"Quote Follow-up Day {day}", "message")
			self.assertNotIn("background", message)
