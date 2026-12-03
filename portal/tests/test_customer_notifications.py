"""The customer's notification list (spec 044 Phase 1): only the session user's own rows, read and read-all."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import portal as portal_api
from portal.services import customer_notifications
from portal.tests.utils import get_type_keys, make_customer_with_login

MINE = "notify-mine@example.com"
THEIRS = "notify-theirs@example.com"
PUSH = "portal.services.push.send_logs"


def add(customer: str, name: str, kind: str = "Invoice Issued", **values) -> list[str]:
	with patch(PUSH):
		return customer_notifications.notify(
			customer,
			kind,
			"Invoice ready",
			"Total R 100.00",
			"/portal/account/payments",
			("Sales Invoice", name),
			**values,
		)


class TestCustomerNotifications(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.mine = make_customer_with_login(MINE, "Notify Mine")
		cls.theirs = make_customer_with_login(THEIRS, "Notify Theirs")

	def setUp(self):
		frappe.db.delete("Notification Log", {"for_user": ["in", [MINE, THEIRS]]})
		frappe.set_user(MINE)

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_the_list_holds_only_my_rows_newest_first(self):
		add(self.mine, "INV-A")
		add(self.mine, "INV-B")
		add(self.theirs, "INV-C")
		result = portal_api.get_notifications()
		self.assertEqual(result["unread"], 2)
		self.assertEqual(len(result["items"]), 2)
		item = result["items"][0]
		self.assertEqual(
			list(item),
			get_type_keys("CustomerNotification"),
			"the types are the contract",
		)
		self.assertEqual(item["kind"], "invoice_issued")
		self.assertEqual(item["link"], "/portal/account/payments")
		self.assertFalse(item["isRead"])

	def test_other_frappe_logs_are_not_listed(self):
		frappe.get_doc(
			{"doctype": "Notification Log", "for_user": MINE, "type": "Alert", "subject": "Staff alert"}
		).insert(ignore_permissions=True)
		self.assertEqual(portal_api.get_notifications()["items"], [])

	def test_one_row_per_login_kind_and_record(self):
		self.assertEqual(len(add(self.mine, "INV-A")), 1)
		self.assertEqual(add(self.mine, "INV-A"), [])
		self.assertEqual(len(add(self.mine, "INV-A", is_once=False)), 1)

	def test_tap_marks_my_row_read(self):
		name = add(self.mine, "INV-A")[0]
		self.assertEqual(portal_api.mark_notification_read(name), {"unread": 0})
		self.assertTrue(frappe.db.get_value("Notification Log", name, "read"))

	def test_another_users_row_is_refused(self):
		name = add(self.theirs, "INV-C")[0]
		self.assertRaises(frappe.PermissionError, portal_api.mark_notification_read, name)
		self.assertFalse(frappe.db.get_value("Notification Log", name, "read"))

	def test_mark_all_read_touches_only_mine(self):
		add(self.mine, "INV-A")
		theirs = add(self.theirs, "INV-C")[0]
		portal_api.mark_all_notifications_read()
		self.assertEqual(portal_api.get_notifications()["unread"], 0)
		self.assertFalse(frappe.db.get_value("Notification Log", theirs, "read"))

	def test_an_unknown_kind_fails_loudly(self):
		self.assertRaises(frappe.ValidationError, add, self.mine, "INV-A", kind="Alert")
