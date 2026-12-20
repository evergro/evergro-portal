"""Our own Web Push (spec 044 Phase 2), with the push service mocked."""

from unittest.mock import MagicMock, patch

import frappe
from frappe.tests.utils import FrappeTestCase
from pywebpush import WebPushException

from portal.api import portal as portal_api
from portal.services import customer_notifications, notifications, push
from portal.tests.utils import make_customer_with_login
from portal.website.service_worker import PATH, ServiceWorkerRenderer

SEND = "portal.services.push.webpush"
MINE = "push-mine@example.com"
THEIRS = "push-theirs@example.com"
SUBSCRIPTION = {
	"endpoint": "https://push.example.com/send/mine",
	"keys": {"p256dh": "BPublicKeyOfTheBrowser", "auth": "authsecret"},
}


def notify(customer: str, name: str = "INV-PUSH"):
	return customer_notifications.notify(
		customer,
		"Invoice Issued",
		"Invoice ready",
		"Total R 100.00",
		"/portal/account/payments",
		("Sales Invoice", name),
	)


class TestPush(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.mine = make_customer_with_login(MINE, "Push Mine")
		cls.theirs = make_customer_with_login(THEIRS, "Push Theirs")

	def setUp(self):
		frappe.db.delete("Web Push Subscription", {"user": ["in", [MINE, THEIRS]]})
		frappe.db.delete("Notification Log", {"for_user": ["in", [MINE, THEIRS]]})
		frappe.db.delete(
			"Customer Notification Setting", {"customer": ["in", [self.mine, self.theirs]], "channel": "Push"}
		)
		frappe.set_user(MINE)

	def tearDown(self):
		frappe.set_user("Administrator")

	def subscribe(self):
		portal_api.save_push_subscription(SUBSCRIPTION)

	def test_keys_are_made_on_a_site_whose_price_position_was_never_filled_in(self):
		position = frappe.db.get_single_value("Evergro Portal Settings", "standard_price_position_percent")
		frappe.db.set_single_value("Evergro Portal Settings", "standard_price_position_percent", 0)
		frappe.db.set_single_value("Evergro Portal Settings", "vapid_public_key", "")
		push.make_keys()
		self.assertTrue(frappe.db.get_single_value("Evergro Portal Settings", "vapid_public_key"))
		frappe.db.set_single_value("Evergro Portal Settings", "standard_price_position_percent", position)

	def test_keys_are_made_once_and_the_private_key_is_never_returned(self):
		push.make_keys()
		key = frappe.db.get_single_value("Evergro Portal Settings", "vapid_public_key")
		push.make_keys()
		self.assertEqual(frappe.db.get_single_value("Evergro Portal Settings", "vapid_public_key"), key)
		status = portal_api.get_push_status()
		self.assertEqual(status, {"publicKey": key, "isSubscribed": False})
		stored = frappe.db.get_single_value("Evergro Portal Settings", "vapid_private_key")
		self.assertNotIn(
			"PRIVATE", stored or "", "the field holds only stars; the key is in the encrypted store"
		)
		self.assertNotIn("PRIVATE", frappe.as_json(status))

	def test_subscribing_saves_the_browser_and_the_push_defaults(self):
		self.subscribe()
		self.assertTrue(portal_api.get_push_status(SUBSCRIPTION["endpoint"])["isSubscribed"])
		self.assertTrue(notifications.is_message_allowed(self.mine, "push", "invoices"))
		self.assertFalse(notifications.is_message_allowed(self.mine, "push", "promotions"))

	def test_a_push_goes_only_to_this_customers_browsers_when_allowed(self):
		self.subscribe()
		frappe.set_user(THEIRS)
		portal_api.save_push_subscription(
			{**SUBSCRIPTION, "endpoint": "https://push.example.com/send/theirs"}
		)
		frappe.set_user("Administrator")
		with patch(SEND) as send:
			notify(self.mine)
		self.assertEqual(
			[call.args[0]["endpoint"] for call in send.call_args_list], [SUBSCRIPTION["endpoint"]]
		)
		payload = frappe.parse_json(send.call_args.kwargs["data"])
		self.assertEqual(payload["title"], "Invoice ready")
		self.assertTrue(payload["url"].startswith("/portal/account/payments?notification="))
		self.assertEqual(send.call_args.kwargs["vapid_claims"]["sub"], push.get_contact())

	def test_no_push_when_the_setting_is_off(self):
		self.subscribe()
		notifications.save_settings(self.mine, "push", {"invoices": False})
		frappe.set_user("Administrator")
		with patch(SEND) as send:
			logs = notify(self.mine)
		send.assert_not_called()
		self.assertEqual(len(logs), 1, "the list still gets the row")

	def test_an_expired_subscription_is_deleted(self):
		self.subscribe()
		frappe.set_user("Administrator")
		gone = WebPushException("Gone", response=MagicMock(status_code=410))
		with patch(SEND, side_effect=gone):
			notify(self.mine)
		self.assertFalse(frappe.db.exists("Web Push Subscription", {"user": MINE}))

	def test_a_user_cannot_delete_anothers_subscription(self):
		self.subscribe()
		frappe.set_user(THEIRS)
		self.assertRaises(
			frappe.PermissionError, portal_api.delete_push_subscription, SUBSCRIPTION["endpoint"]
		)
		frappe.set_user(MINE)
		portal_api.delete_push_subscription(SUBSCRIPTION["endpoint"])
		self.assertFalse(frappe.db.exists("Web Push Subscription", {"user": MINE}))

	def test_an_invalid_subscription_is_refused(self):
		self.assertRaises(frappe.ValidationError, portal_api.save_push_subscription, {"endpoint": "http://x"})


class TestServiceWorker(FrappeTestCase):
	def test_the_worker_is_served_from_the_root_as_javascript(self):
		renderer = ServiceWorkerRenderer(path=PATH)
		if not renderer.can_render():
			self.skipTest("The frontend is not built on this site")
		response = renderer.render()
		self.assertTrue(response.content_type.startswith("text/javascript"))
		self.assertEqual(response.headers["Cache-Control"], "no-cache")
		self.assertFalse(ServiceWorkerRenderer(path="other.js").can_render())
