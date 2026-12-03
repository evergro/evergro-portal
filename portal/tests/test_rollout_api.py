import json

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import rollout as rollout_api
from portal.tests.rollout_utils import make_customer
from portal.tests.utils import make_user


class TestRolloutApi(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")

	def test_it_returns_one_outcome_per_customer_with_the_agreed_keys(self):
		customer = make_customer("Api Invite", "api-invite@example.com")
		result = rollout_api.invite_customers(json.dumps([customer, "No Such Customer"]))
		self.assertEqual(
			result,
			[
				{"customer": customer, "outcome": "Invited"},
				{"customer": "No Such Customer", "outcome": "Not found"},
			],
		)

	def test_the_status_has_one_row_per_known_customer(self):
		customer = make_customer("Api Status", "api-status@example.com")
		rows = rollout_api.get_rollout_status(json.dumps([customer, "No Such Customer"]))
		self.assertEqual([(row["customer"], row["status"]) for row in rows], [(customer, "Ready to invite")])

	def test_a_user_who_is_not_a_system_manager_is_refused(self):
		customer = make_customer("Api Refused", "api-refused@example.com")
		frappe.set_user(make_user("api-plain@example.com"))
		# Frappe skips role checks while flags.in_test is set
		self.addCleanup(setattr, frappe.flags, "in_test", True)
		frappe.flags.in_test = False
		for call in (rollout_api.invite_customers, rollout_api.get_rollout_status):
			with self.assertRaises(frappe.PermissionError):
				call(json.dumps([customer]))

	def test_a_sales_manager_reads_the_status_but_cannot_invite(self):
		customer = make_customer("Api Sales Read", "api-sales-read@example.com")
		user = make_user("api-sales-manager@example.com")
		frappe.get_doc("User", user).add_roles("Sales Manager")
		frappe.set_user(user)
		self.addCleanup(setattr, frappe.flags, "in_test", True)
		frappe.flags.in_test = False
		self.assertEqual(len(rollout_api.get_rollout_status(json.dumps([customer]))), 1)
		with self.assertRaises(frappe.PermissionError):
			rollout_api.invite_customers(json.dumps([customer]))
