"""Push for visits (spec 036 Phase 2), with Frappe's relay mocked: the relay needs Frappe Cloud credentials."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import notifications, push
from portal.tests.utils import make_customer_with_login
from portal.website.service_worker import PATH, ServiceWorkerRenderer

SEND = "frappe.push_notification.PushNotification.send_notification_to_user"
ENABLED = "portal.services.push.is_relay_enabled"


class TestPush(FrappeTestCase):
	def setUp(self):
		self.mine = make_customer_with_login("push-mine@example.com", "Push Mine")
		self.theirs = make_customer_with_login("push-theirs@example.com", "Push Theirs")

	def send(self, customer: str, is_enabled: bool = True):
		with patch(ENABLED, return_value=is_enabled), patch(SEND, return_value=True) as send:
			count = push.send_to_customer(customer, "reminders", "We come tomorrow", "Body", "/portal")
		return count, send

	def test_push_is_off_until_the_customer_allows_it(self):
		self.assertFalse(notifications.is_message_allowed(self.mine, "push", "reminders"))
		count, send = self.send(self.mine)
		self.assertEqual(count, 0)
		send.assert_not_called()

	def test_an_allowed_reminder_goes_to_this_customers_logins_only(self):
		notifications.save_settings(self.mine, "push", {"reminders": True})
		count, send = self.send(self.mine)
		self.assertEqual(count, 1)
		self.assertEqual([call.args[0] for call in send.call_args_list], ["push-mine@example.com"])

	def test_nothing_is_sent_while_the_relay_is_off(self):
		notifications.save_settings(self.mine, "push", {"reminders": True})
		count, send = self.send(self.mine, is_enabled=False)
		self.assertEqual(count, 0)
		send.assert_not_called()

	def test_email_defaults_are_unchanged(self):
		self.assertTrue(notifications.is_message_allowed(self.theirs, "email", "reminders"))


class TestServiceWorker(FrappeTestCase):
	def test_the_worker_is_served_from_the_root_as_javascript(self):
		renderer = ServiceWorkerRenderer(path=PATH)
		if not renderer.can_render():
			self.skipTest("The frontend is not built on this site")
		response = renderer.render()
		self.assertTrue(response.content_type.startswith("text/javascript"))
		self.assertEqual(response.headers["Cache-Control"], "no-cache")
		self.assertFalse(ServiceWorkerRenderer(path="other.js").can_render())
