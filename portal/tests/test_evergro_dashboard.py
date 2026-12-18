"""The Evergro workspace cards and chart: each one counts what its click-through list shows (spec 061, lane 4a)."""

import json

import frappe
from frappe.desk.doctype.dashboard_chart.dashboard_chart import get_group_by_chart_config
from frappe.desk.doctype.number_card.number_card import get_result
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, getdate, nowdate

PREFIX = "ZZ Dashboard Test "
CARDS = {
	"Active Subscriptions": ("Subscription", {"status": "Active"}, {"status": "Cancelled"}),
	"Visits This Week": (
		"Service Visit",
		{"scheduled_date": nowdate()},
		{"scheduled_date": add_days(nowdate(), -60)},
	),
	"Visits Skipped or Rescheduled This Month": (
		"Service Visit",
		{"status": "Skipped", "scheduled_date": nowdate()},
		{"status": "Upcoming", "scheduled_date": nowdate()},
	),
	"Quotes Open": ("Quotation", {"docstatus": 1, "status": "Open"}, {"docstatus": 1, "status": "Lost"}),
	"Quotes Accepted This Month": ("Quotation", {"status": "Ordered"}, {"status": "Open"}),
	"Waitlist Leads": ("CRM Lead", {"status": "Waitlist"}, {"status": "New"}),
	"Payments Failed This Month": ("Paystack Payment Log", {"status": "Failed"}, {"status": "Pending"}),
}


def get_card_filters(card) -> list:
	"""The filters Desk applies when the card is shown and when it is clicked."""
	return json.loads(card.filters_json)


def count_card(card, filters: list) -> int:
	return int(get_result(card.as_dict(), filters))


def count_list(card, filters: list) -> int:
	return len(frappe.get_list(card.document_type, filters=filters, fields=["name"], limit_page_length=0))


def insert_row(doctype: str, name: str, values: dict, created: list):
	"""A bare row with no validation: the card only reads its columns."""
	frappe.get_doc({"doctype": doctype, "name": name, **values}).db_insert()
	created.append((doctype, name))


class TestEvergroDashboard(FrappeTestCase):
	def setUp(self):
		self.created = []

	def tearDown(self):
		for doctype, name in self.created:
			frappe.db.delete(doctype, {"name": name})
		frappe.db.delete("Has Role", {"parent": ["like", f"{PREFIX}%"]})
		frappe.db.delete("Dynamic Link", {"parent": ["like", f"{PREFIX}%"]})

	def assert_card_matches_list(self, name: str, make_matching, make_other, filters=None):
		card = frappe.get_doc("Number Card", name)
		filters = filters if filters is not None else get_card_filters(card)
		before = count_card(card, filters)
		self.assertEqual(before, count_list(card, filters), name)
		make_matching()
		make_other()
		self.assertEqual(count_card(card, filters), before + 1, name)
		self.assertEqual(count_list(card, filters), before + 1, name)

	def test_document_type_cards_count_the_list_they_open(self):
		for label, (doctype, matching, other) in CARDS.items():
			with self.subTest(label):
				self.assert_card_matches_list(
					label,
					lambda doctype=doctype, matching=matching, label=label: insert_row(
						doctype, f"{PREFIX}{label} yes", matching, self.created
					),
					lambda doctype=doctype, other=other, label=label: insert_row(
						doctype, f"{PREFIX}{label} no", other, self.created
					),
				)

	def test_portal_logins_count_enabled_website_users_with_the_customer_role(self):
		def make(name, enabled, role):
			email = f"{PREFIX}{name}@example.com"
			insert_row(
				"User", email, {"enabled": enabled, "user_type": "Website User", "email": email}, self.created
			)
			frappe.get_doc(
				{
					"doctype": "Has Role",
					"parent": email,
					"parenttype": "User",
					"parentfield": "roles",
					"role": role,
				}
			).db_insert()

		self.assert_card_matches_list(
			"Portal Logins", lambda: make("yes", 1, "Customer"), lambda: make("no", 0, "Customer")
		)

	def test_cards_expiring_next_month_use_the_month_the_card_email_uses(self):
		target = getdate(add_months(nowdate(), 1))
		other = getdate(add_months(nowdate(), 3))
		# The dynamic filters are JavaScript in Desk; this is the same month and year in Python
		filters = get_card_filters(frappe.get_doc("Number Card", "Cards Expiring Next Month"))
		filters += [
			["Paystack Customer Authorization", "exp_year", "=", str(target.year)],
			[
				"Paystack Customer Authorization",
				"exp_month",
				"in",
				[str(target.month), f"{target.month:02d}"],
			],
		]

		def make(name, month, active=1):
			insert_row(
				"Paystack Customer Authorization",
				f"{PREFIX}{name}",
				{
					"active": active,
					"customer": "Guest",
					"exp_month": f"{month.month:02d}",
					"exp_year": str(month.year),
				},
				self.created,
			)

		self.assert_card_matches_list(
			"Cards Expiring Next Month", lambda: make("yes", target), lambda: make("no", other), filters
		)
		self.assertIn(
			"add_months",
			frappe.db.get_value("Number Card", "Cards Expiring Next Month", "dynamic_filters_json"),
		)

	def test_waitlist_chart_groups_lead_addresses_by_suburb(self):
		chart = frappe.get_doc("Dashboard Chart", "Waitlist by Suburb")
		filters = json.loads(chart.filters_json)

		def make(name, suburb, doctype):
			insert_row("Address", f"{PREFIX}{name}", {"address_line2": suburb}, self.created)
			frappe.get_doc(
				{
					"doctype": "Dynamic Link",
					"parent": f"{PREFIX}{name}",
					"parenttype": "Address",
					"parentfield": "links",
					"link_doctype": doctype,
					"link_name": "X",
				}
			).db_insert()

		make("lead", "Zz Waitsuburb", "CRM Lead")
		make("customer", "Zz Customersuburb", "Customer")
		config = get_group_by_chart_config(chart, filters)
		counts = dict(zip(config["labels"], config["datasets"][0]["values"], strict=True))
		self.assertEqual(counts["Zz Waitsuburb"], 1)
		self.assertNotIn("Zz Customersuburb", counts)

	def test_every_card_is_a_document_type_card_with_a_list_to_open(self):
		names = [*CARDS, "Portal Logins", "Cards Expiring Next Month"]
		for name in names:
			card = frappe.get_doc("Number Card", name)
			self.assertEqual(card.type, "Document Type", name)
			self.assertEqual(card.module, "Evergro", name)

	def test_the_workspace_on_the_site_shows_every_card_and_the_chart(self):
		"""A Workspace file is synced by its `modified` stamp: an edit that keeps the old stamp never reaches a site."""
		blocks = json.loads(frappe.db.get_value("Workspace", "Evergro", "content"))
		shown = {block["data"].get("number_card_name") for block in blocks if block["type"] == "number_card"}
		listed = {row.number_card_name for row in frappe.get_doc("Workspace", "Evergro").number_cards}
		self.assertEqual(shown, listed)
		self.assertTrue({*CARDS, "Portal Logins", "Cards Expiring Next Month"} <= shown)
		self.assertTrue(any(block["type"] == "chart" for block in blocks))
