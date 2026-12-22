"""A fake Meta for the WhatsApp tests: nothing leaves the machine, every payload is kept, and webhooks are posted as
Meta posts them."""

import json
from unittest.mock import Mock, patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services.whatsapp import records

ACCOUNT = "Portal Test Account"
PHONE_ID = "portal-test-phone-id"
UPSTREAM = "frappe_whatsapp.frappe_whatsapp.doctype.{0}.{0}.make_post_request"


def make_account() -> str:
	if not frappe.db.exists("WhatsApp Account", ACCOUNT):
		frappe.get_doc(
			{
				"doctype": "WhatsApp Account",
				"account_name": ACCOUNT,
				"status": "Active",
				"url": "https://meta.invalid",
				"version": "v0",
				"phone_id": PHONE_ID,
				"business_id": "business",
				"app_id": "app",
				"token": "not-a-real-token",
				"webhook_verify_token": "verify",
				"is_default_incoming": 1,
				"is_default_outgoing": 1,
			}
		).insert(ignore_permissions=True)
	return ACCOUNT


def allow_marketing(case) -> None:
	"""As on a site with the hub's STOP handling and a number that has not opted out."""
	for name, value in (("has_stop_handling", True), ("has_opted_out", False)):
		patcher = patch(f"portal.services.whatsapp.consent.{name}", return_value=value)
		patcher.start()
		case.addCleanup(patcher.stop)


def send_now(notification: str, doc) -> None:
	from frappe_whatsapp.utils import _send_whatsapp_notification

	_send_whatsapp_notification(notification, doc.doctype, doc.name)


class WhatsAppTestCase(FrappeTestCase):
	"""With a fake Meta, the hub's STOP handling present and nobody opted out."""

	def setUp(self):
		frappe.set_user("Administrator")
		make_account()
		self.sent = []
		for doctype in ("whatsapp_message", "whatsapp_notification", "whatsapp_templates"):
			self.start(patch(UPSTREAM.format(doctype), self.fake_post))
		# `frappe_whatsapp` sends after the commit, which a test never makes
		self.start(patch("frappe_whatsapp.utils._schedule_whatsapp_notification", send_now))
		consent = "portal.services.whatsapp.consent."
		self.has_hub = self.start(patch(consent + "has_stop_handling", return_value=True))
		self.opted_out = self.start(patch(consent + "has_opted_out", return_value=False))
		self.start(
			patch(consent + "is_stop_or_start", lambda text: (text or "").lower() in ("stop", "start"))
		)
		# The hub's words, as far as these tests need them
		self.start(patch(consent + "is_for_a_person", lambda text: "complaint" in text.lower()))
		self.is_staff = self.start(patch(consent + "is_supplier_or_staff", return_value=False))

	def start(self, patcher):
		mock = patcher.start()
		self.addCleanup(patcher.stop)
		return mock

	def fake_post(self, url, headers=None, data=None):
		payload = json.loads(data)
		self.sent.append(payload)
		response = {
			"messages": [{"id": f"wamid.{frappe.generate_hash(length=12)}"}],
			"id": "1",
			"status": "PENDING",
		}
		frappe.flags.integration_request = Mock(json=Mock(return_value=response))
		return response

	def switch_on(self, *names: str) -> None:
		for name in names:
			frappe.db.set_value(records.NOTIFICATION, name, "disabled", 0)
			self.addCleanup(self.switch_off, name)
		frappe.cache().delete_value("whatsapp_notification_map")

	def switch_off(self, name: str) -> None:
		frappe.db.set_value(records.NOTIFICATION, name, "disabled", 1)
		frappe.cache().delete_value("whatsapp_notification_map")


def post_webhook(sender: str, message: dict, message_id: str | None = None) -> str:
	"""One message as Meta's webhook posts it, handled by `frappe_whatsapp` as a guest."""
	from frappe_whatsapp.utils.webhook import post

	message_id = message_id or f"wamid.in.{frappe.generate_hash(length=12)}"
	data = {
		"entry": [
			{
				"changes": [
					{
						"value": {
							"metadata": {"phone_number_id": PHONE_ID},
							"messages": [{"from": sender, "id": message_id, **message}],
						}
					}
				]
			}
		]
	}
	user = frappe.session.user
	frappe.set_user("Guest")
	frappe.local.form_dict = frappe._dict(data)
	try:
		post()
	finally:
		frappe.set_user(user)
	return message_id


def quick_reply(context: str, label: str) -> dict:
	"""A tap on a template's quick reply button."""
	return {"type": "button", "context": {"id": context}, "button": {"text": label, "payload": label}}


def interactive(context: str, kind: str, key: str) -> dict:
	"""A tap on a button (`button_reply`) or list row (`list_reply`) of our own message."""
	return {
		"type": "interactive",
		"context": {"id": context},
		"interactive": {"type": kind, kind: {"id": key}},
	}


def typed(context: str, text: str) -> dict:
	return {"type": "text", "context": {"id": context}, "text": {"body": text}}


def form(context: str, response: dict) -> dict:
	reply = {"response_json": json.dumps(response)}
	return {
		"type": "interactive",
		"context": {"id": context},
		"interactive": {"type": "nfm_reply", "nfm_reply": reply},
	}
