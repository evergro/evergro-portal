"""The templates against Meta's documented limits and formats, the payload each one sends, the button addresses and the
patch that gives old templates buttons (spec 068 Phase 3)."""

import re
from urllib.parse import parse_qs, urlparse

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils.verified_command import _sign_message

from portal.patches import give_whatsapp_templates_buttons as patch_buttons
from portal.patches.rewrite_whatsapp_templates_in_one_voice import get_voice_body
from portal.services.whatsapp import links, records, wording
from portal.tests import whatsapp_utils as meta

VARIABLE = re.compile(r"\{\{(\d)\}\}")


class TestMetaLimits(FrappeTestCase):
	def test_every_template_fits(self):
		for message in wording.get_messages():
			name = message.name
			variables = [int(number) for number in VARIABLE.findall(message.body)]
			self.assertEqual(variables, list(range(1, len(variables) + 1)), name)
			self.assertEqual(len(message.samples), len(variables), name)
			self.assertFalse([sample for sample in message.samples if "," in sample], name)
			self.assertLessEqual(len(message.body), 1024, name)
			self.assertFalse(VARIABLE.match(message.body) or message.body.rstrip().endswith("}}"), name)
			self.assertNotIn("\n\n\n", message.body)
			self.assertLessEqual(len(message.header or ""), 60, name)
			self.assertNotIn("\n", message.header or "")
			self.assertLessEqual(len(message.footer), 60, name)
			self.assertTrue(1 <= len(message.buttons) <= 10, name)
			self.assertTrue(all(len(button.label) <= 25 for button in message.buttons), name)
			self.assertLessEqual(len([button for button in message.buttons if button.url]), 2, name)
			# Quick replies stand together
			kinds = [button.url is None for button in message.buttons]
			self.assertEqual(kinds, sorted(kinds, reverse=True), name)

	def test_follow_ups_and_their_buttons(self):
		for message in wording.get_follow_ups():
			self.assertEqual(message.category, "MARKETING")
			self.assertEqual(message.footer, "Reply STOP to stop these messages")
			self.assertEqual(
				[b.label for b in message.buttons], ["Change something", "Not now", "View my quote"]
			)


class TestButtonAddresses(FrappeTestCase):
	def test_our_links_keep_their_path_and_query(self):
		site = links.get_site_url()
		self.assertEqual(links.get_button_path(f"{site}/quote/QTN-1?key=abc"), "quote/QTN-1?key=abc")
		self.assertEqual(links.get_button_path("/portal/schedule/SV 1"), "portal/schedule/SV%201")
		self.assertEqual(links.get_button_path(None), "portal")

	def test_an_off_site_link_goes_through_a_signed_redirect(self):
		path = links.get_button_path("https://elsewhere.example.org/a?b=1&c=2")
		parsed = urlparse(path)
		self.assertEqual(parsed.path, links.OPEN_LINK)
		query, signature = parsed.query.split("&_signature=")
		self.assertEqual(parse_qs(query)["to"], ["https://elsewhere.example.org/a?b=1&c=2"])
		self.assertEqual(signature, _sign_message(query))

	def test_the_redirect_refuses_an_unsigned_address(self):
		from portal.api.whatsapp import open_link

		frappe.local.request = frappe._dict(method="GET", query_string=b"to=https://evil.example.org")
		frappe.local.flags.in_test = True
		frappe.local.response = frappe._dict()
		try:
			open_link("https://evil.example.org")
			self.assertNotEqual(frappe.local.response.get("type"), "redirect")
		finally:
			del frappe.local.request


class TestPayloads(meta.WhatsAppTestCase):
	def setUp(self):
		super().setUp()
		frappe.db.set_value(
			"Company",
			frappe.db.get_single_value("Global Defaults", "default_company"),
			"custom_google_review_url",
			"https://g.page/r/evergro-test/review",
		)
		records.make_records()

	def test_every_template_sends_what_meta_documents(self):
		for message in wording.get_messages():
			notification = frappe.get_doc(records.NOTIFICATION, records.get_notification_name(message))
			notification.disabled = 0
			values = {field: f"value {number}" for number, field in enumerate(records.FIELDS, 1)}
			log = frappe.get_doc(
				{
					"doctype": "Notification Log",
					"type": message.kind,
					"subject": message.kind,
					"custom_whatsapp_to": "27825550101",
					"custom_whatsapp_template": message.name if message.notification else None,
					"custom_whatsapp_button_path": "quote/QTN-1?key=abc",
					"custom_whatsapp_attachment": "https://example.org/quote.pdf",
					**values,
				}
			)
			self.sent.clear()
			notification.send_template_message(log)
			self.assertEqual(len(self.sent), 1, message.name)
			payload = self.sent[0]
			self.assertEqual((payload["messaging_product"], payload["type"]), ("whatsapp", "template"))
			self.assertEqual(payload["template"]["name"], message.name)
			self.assertEqual(payload["template"]["language"], {"code": "en"})
			components = payload["template"]["components"]
			count = len(VARIABLE.findall(message.body))
			self.assertEqual(components[0]["type"], "body")
			self.assertEqual(
				components[0]["parameters"],
				[{"type": "text", "text": f"value {number}"} for number in range(1, count + 1)],
				message.name,
			)
			expected = [
				{
					"type": "button",
					"sub_type": "url",
					"index": str(index),
					"parameters": [{"type": "text", "text": "quote/QTN-1?key=abc"}],
				}
				for index, button in enumerate(message.buttons)
				if button.url == "link"
			]
			self.assertEqual([row for row in components if row["type"] == "button"], expected, message.name)
			headers = [row for row in components if row["type"] == "header"]
			self.assertEqual(bool(headers), message.has_document)
			if headers:
				self.assertEqual(
					headers[0]["parameters"][0]["document"],
					{"link": "https://example.org/quote.pdf", "filename": "Quote.pdf"},
				)

	def test_a_template_submits_with_header_footer_and_buttons(self):
		for name in ("quote_follow_up_day_1-en", "welcome-en"):
			template = frappe.get_doc(records.TEMPLATE, name)
			# The owner picks the account when the template is first saved
			template.whatsapp_account = meta.ACCOUNT
			template.after_insert()
		follow_up, welcome = self.sent
		site = links.get_site_url()
		by_type = {row["type"]: row for row in follow_up["components"]}
		self.assertEqual(len(by_type["BODY"]["example"]["body_text"][0]), 4)
		self.assertEqual(by_type["FOOTER"]["text"], "Reply STOP to stop these messages")
		self.assertEqual(
			by_type["BUTTONS"]["buttons"],
			[
				{"type": "QUICK_REPLY", "text": "Change something"},
				{"type": "QUICK_REPLY", "text": "Not now"},
				{
					"type": "URL",
					"text": "View my quote",
					"url": site + "/{{1}}",
					"example": [site + "/portal"],
				},
			],
		)
		header = next(row for row in welcome["components"] if row["type"] == "header")
		self.assertEqual(
			header, {"type": "header", "format": "TEXT", "text": "Welcome to Evergro Landscapers"}
		)

	def test_security_buttons_open_the_password_reset(self):
		for name in ("security_new_device-en", "security_password_changed-en"):
			(button,) = frappe.get_doc(records.TEMPLATE, name).buttons
			self.assertEqual(
				(button.url_type, button.website_url), ("Static", links.get_site_url("/login?forgot=1"))
			)


class TestButtonsPatch(FrappeTestCase):
	def make_old(self, name: str, **values) -> None:
		"""The template and Notification as spec 066 shipped them."""
		record = f"{name}-en"
		kind = next(message.kind for message in wording.MESSAGES if message.name == name)
		frappe.db.set_value(
			records.TEMPLATE,
			record,
			{
				"template": get_voice_body(name),
				"header_type": "",
				"header": None,
				"footer": None,
				"id": None,
				**values,
			},
		)
		frappe.db.delete("WhatsApp Button", {"parent": record})
		notification = frappe.get_doc(records.NOTIFICATION, kind)
		notification.update(
			{
				"condition": f'doc.type == "{kind}" and doc.custom_whatsapp_to',
				"fields": [{"field_name": field} for field in patch_buttons.OLD_FIELDS],
				"button_fields": None,
				"disabled": 0,
			}
		)
		notification.save(ignore_permissions=True)

	def test_it_updates_what_is_as_shipped_and_keeps_the_rest_on_two_runs(self):
		meta.make_account()
		records.make_records()
		self.make_old("visit_done")
		self.make_old("plan_changed", template="Hi {{1}}, staff words {{2}} here.")
		self.make_old("card_expiring", id="12345")
		patch_buttons.execute()
		patch_buttons.execute()
		done = frappe.get_doc(records.TEMPLATE, "visit_done-en")
		self.assertEqual((done.header, len(done.buttons)), ("Your visit is done", 1))
		notification = frappe.get_doc(records.NOTIFICATION, "Visit Done")
		self.assertEqual([row.field_name for row in notification.fields], list(records.FIELDS[:2]))
		self.assertEqual(notification.button_fields, records.BUTTON_FIELD)
		self.assertEqual(notification.disabled, 0)
		self.assertIn("not doc.custom_whatsapp_template", notification.condition)
		for name in ("plan_changed", "card_expiring"):
			template = frappe.get_doc(records.TEMPLATE, f"{name}-en")
			self.assertEqual((template.footer, template.buttons), (None, []), name)
		self.assertEqual(len(frappe.get_doc(records.NOTIFICATION, "Plan Changed").fields), 3)
