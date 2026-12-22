"""The quote follow-ups on WhatsApp and what each answer does, from a simulated webhook to the ToDo, Comment or Lost
status (spec 068 Phase 4)."""

import json
from unittest.mock import patch

import frappe
from erpnext.selling.doctype.quotation.quotation import make_sales_order
from frappe.utils import add_days, add_to_date, now_datetime, nowdate

from portal.services import quote_link, shipped_records
from portal.services.quote_follow_up import get_due_follow_ups
from portal.services.whatsapp import follow_up, records, replies, wording
from portal.tests import whatsapp_utils as meta
from portal.tests.test_quote_follow_up import make_quotation
from portal.tests.test_quote_follow_up_sender import make_staff
from portal.tests.utils import make_customer_with_login

SETTINGS = "Evergro Portal Settings"
STAFF = "wa-quote-staff@example.com"
EMAIL = "wa-quote-customer@example.com"
PHONE = "27825550101"


class ReplyCase(meta.WhatsAppTestCase):
	def setUp(self):
		super().setUp()
		records.make_records()
		make_staff(STAFF, "Ntando")
		frappe.db.set_single_value(SETTINGS, "quote_follow_up_agent", None)
		self.customer = make_customer_with_login(f"{frappe.generate_hash(length=8)}-{EMAIL}", "Thandi Test")
		frappe.db.set_value("Customer", self.customer, "mobile_no", "0825550101")
		for message in wording.get_follow_ups():
			self.switch_on(message.notification)

	def make_quote(self, age: int = 1, owner: str = STAFF, **values):
		quotation = make_quotation(self.customer, age)
		quotation.db_set({"owner": owner, "contact_mobile": None, **values})
		quotation.reload()
		return quotation

	def follow_up(self, quotation, day: int = 1) -> str:
		"""Sends the follow-up and returns Meta's id of it."""
		self.assertTrue(follow_up.send_follow_up(quotation, day))
		return self.last_sent_id()

	def last_sent_id(self) -> str:
		return frappe.db.get_value(
			"WhatsApp Message", {"type": "Outgoing"}, "message_id", order_by="creation desc"
		)

	def tap(self, context: str, label: str, sender: str = PHONE) -> None:
		self.sent.clear()
		meta.post_webhook(sender, meta.quick_reply(context, label))

	def answer(self, message: dict) -> None:
		self.sent.clear()
		meta.post_webhook(PHONE, message)

	def texts(self) -> list[str]:
		return [
			row["text"]["body"] if row["type"] == "text" else row["interactive"]["body"]["text"]
			for row in self.sent
		]

	def todos(self, quotation) -> list:
		return frappe.get_all(
			"ToDo",
			filters={"reference_type": "Quotation", "reference_name": quotation.name},
			fields=["allocated_to", "description", "status"],
			order_by="creation asc",
		)

	def comments(self, quotation) -> str:
		return " | ".join(
			frappe.get_all(
				"Comment",
				filters={
					"reference_doctype": "Quotation",
					"reference_name": quotation.name,
					"comment_type": "Comment",
				},
				pluck="content",
				order_by="creation asc",
			)
		)

	def status(self, quotation) -> str:
		return frappe.db.get_value("Quotation", quotation.name, "status")


class TestFollowUps(ReplyCase):
	def test_each_day_sends_its_template_once_signed_by_the_maker(self):
		for day in (1, 3, 7):
			# Quotes left by the other tests of this class must not answer for this one
			frappe.db.set_value("Quotation", {"status": "Open"}, "status", "Lost")
			quotation = self.make_quote(age=day)
			self.sent.clear()
			follow_up.send_quote_follow_ups()
			follow_up.send_quote_follow_ups()
			mine = [row for row in self.sent if row["to"] == PHONE]
			self.assertEqual(len(mine), 1, day)
			self.assertEqual(mine[0]["template"]["name"], f"quote_follow_up_day_{day}")
			body = [row["text"] for row in mine[0]["template"]["components"][0]["parameters"]]
			self.assertEqual(body[:2], ["Thandi", "Ntando"])
			about = {"document_name": quotation.name, "type": f"Quote Follow-up Day {day}"}
			self.assertEqual(frappe.db.count("Notification Log", about), 1)

	def test_a_quote_nobody_made_is_signed_by_the_team(self):
		quotation = self.make_quote(owner="Administrator")
		self.sent.clear()
		self.follow_up(quotation)
		template = self.sent[0]["template"]
		self.assertEqual(template["name"], "quote_follow_up_day_1_team")
		self.assertEqual(len(template["components"][0]["parameters"]), 3)

	def test_nothing_goes_without_stop_handling_to_an_opted_out_number_or_against_the_switch(self):
		quotation = self.make_quote()
		self.has_hub.return_value = False
		follow_up.send_quote_follow_ups()
		self.has_hub.return_value = True
		self.opted_out.return_value = True
		self.assertFalse(follow_up.send_follow_up(quotation, 1))
		self.opted_out.return_value = False
		from portal.services import notifications

		notifications.save_settings(self.customer, "whatsapp", {"invoices": False})
		self.assertFalse(follow_up.send_follow_up(quotation, 1))
		self.assertEqual(self.sent, [])

	def test_a_switched_off_template_writes_no_log_so_it_can_go_later(self):
		quotation = self.make_quote()
		frappe.db.set_value(records.NOTIFICATION, "Quote Follow-up Day 1", "disabled", 1)
		self.assertFalse(follow_up.send_follow_up(quotation, 1))
		self.assertFalse(
			frappe.db.exists(
				"Notification Log", {"document_name": quotation.name, "type": "Quote Follow-up Day 1"}
			)
		)

	def test_an_answered_quote_gets_no_more_whatsapp_or_email_follow_ups(self):
		shipped_records.make_missing_records()
		frappe.db.set_value("Notification", "Quote Follow-up Day 3", "enabled", 1)
		self.addCleanup(frappe.db.set_value, "Notification", "Quote Follow-up Day 3", "enabled", 0)
		quotation = self.make_quote(age=3)
		self.assertIn(quotation.name, [row.name for row, _day in get_due_follow_ups()])
		self.tap(self.follow_up(quotation, 3), "Change something")
		self.assertNotIn(quotation.name, [row.name for row, _day in get_due_follow_ups()])
		self.assertNotIn(quotation.name, follow_up.get_quotes_of_day(3))
		self.assertEqual(quote_link.get_status(frappe.get_doc("Quotation", quotation.name)), "open")


class TestChangeSomething(ReplyCase):
	def test_without_a_published_form_the_question_then_the_typed_words(self):
		frappe.db.set_value("WhatsApp Flow", wording.FLOW_NAME, "status", "Draft")
		quotation = self.make_quote()
		phone_todo = frappe.get_doc(
			{
				"doctype": "ToDo",
				"allocated_to": STAFF,
				"reference_type": "Quotation",
				"reference_name": quotation.name,
				"description": "Phone Thandi about quote",
			}
		).insert(ignore_permissions=True)
		self.tap(self.follow_up(quotation), "Change something")
		self.assertIn(f"What would you like to change on quote {quotation.name}?", self.texts()[0])
		self.assertIn("I will look at it", self.texts()[0])
		self.assertEqual(self.status(quotation), "Replied")
		self.assertEqual(frappe.db.get_value("ToDo", phone_todo.name, "status"), "Closed")
		(todo,) = [row for row in self.todos(quotation) if row.status == "Open"]
		self.assertEqual(todo.allocated_to, STAFF)
		self.assertIn("wants to change quote", todo.description)
		self.assertIn("see their message", todo.description)

		self.answer(meta.typed(self.last_sent_id_of_question(quotation), "Only <b>front</b> lawn please"))
		self.assertIn("I have your message", self.texts()[0])
		(todo,) = [row for row in self.todos(quotation) if row.status == "Open"]
		self.assertIn("Only &lt;b&gt;front&lt;/b&gt; lawn please", todo.description)
		self.assertIn("Only &lt;b&gt;front&lt;/b&gt; lawn please", self.comments(quotation))

	def last_sent_id_of_question(self, quotation) -> str:
		return frappe.db.get_value(
			"WhatsApp Message",
			{"type": "Outgoing", "label": ["like", f"Evergro quote %: {quotation.name}"]},
			"message_id",
			order_by="creation desc",
		)

	def test_a_published_form_is_sent_and_its_answer_reaches_the_todo(self):
		frappe.db.set_value("WhatsApp Flow", wording.FLOW_NAME, {"status": "Published", "flow_id": "123"})
		self.addCleanup(
			frappe.db.set_value, "WhatsApp Flow", wording.FLOW_NAME, {"status": "Draft", "flow_id": None}
		)
		quotation = self.make_quote()
		self.tap(self.follow_up(quotation), "Change something")
		(sent,) = self.sent
		self.assertEqual(sent["interactive"]["type"], "flow")
		self.assertEqual(sent["interactive"]["footer"], {"text": "It takes less than a minute"})
		self.assertEqual(sent["interactive"]["action"]["parameters"]["flow_cta"], "Open the form")
		context = frappe.db.get_value(
			"WhatsApp Message",
			{"type": "Outgoing", "content_type": "flow"},
			"message_id",
			order_by="creation desc",
		)
		self.answer(
			meta.form(context, {"changes": ["day", "plan", "bogus"], "note": "Fridays", "contact": "phone"})
		)
		self.assertEqual(
			self.texts(),
			[
				f"Thank you, Thandi. I have your request to change the plan, the day on quote {quotation.name}. "
				"I will look at it and come back to you by phone."
			],
		)
		(todo,) = [row for row in self.todos(quotation) if row.status == "Open"]
		for words in (
			"To change: the plan, the day.",
			"In their words: &quot;Fridays&quot;.",
			"Reach them: Phone call.",
		):
			self.assertIn(words, todo.description.replace('"', "&quot;"))
		self.assertIn("Fridays", self.comments(quotation))

	def test_a_wrong_number_or_an_unknown_message_changes_nothing(self):
		quotation = self.make_quote()
		context = self.follow_up(quotation)
		self.tap(context, "Change something", sender="27829999999")
		self.tap("wamid.unknown", "Change something")
		self.assertEqual((self.sent, self.status(quotation), self.todos(quotation)), ([], "Open", []))
		self.assertTrue(frappe.db.exists("WhatsApp Message", {"type": "Incoming", "from": "27829999999"}))

	def test_a_repeated_webhook_acts_once(self):
		quotation = self.make_quote()
		context = self.follow_up(quotation)
		self.sent.clear()
		for _attempt in range(2):
			meta.post_webhook(PHONE, meta.quick_reply(context, "Change something"), "wamid.in.repeat")
		self.assertEqual(len(self.sent), 1)
		self.assertEqual(len(self.todos(quotation)), 1)

	def test_an_expired_quote_gets_a_polite_answer_and_a_todo_and_no_change(self):
		quotation = self.make_quote()
		context = self.follow_up(quotation)
		quotation.db_set("valid_till", add_days(nowdate(), -1))
		self.tap(context, "Change something")
		self.assertIn("has run out", self.texts()[0])
		self.assertEqual(self.status(quotation), "Open")
		self.assertEqual(len(self.todos(quotation)), 1)

	def test_an_accepted_or_lost_quote_only_gets_the_polite_answer(self):
		for status in ("Ordered", "Lost"):
			quotation = self.make_quote()
			context = self.follow_up(quotation)
			quotation.db_set("status", status)
			for label in ("Change something", "Not now"):
				self.tap(context, label)
				self.assertIn("already accepted or closed", self.texts()[0], status)
			self.assertEqual((self.status(quotation), self.todos(quotation)), (status, []))

	def test_a_fault_keeps_the_customers_message_and_undoes_the_half_done_answer(self):
		quotation = self.make_quote()
		context = self.follow_up(quotation)
		with patch("portal.services.whatsapp.answers.Answer.get_change_question", side_effect=RuntimeError):
			self.tap(context, "Change something")
		self.assertTrue(
			frappe.db.exists("WhatsApp Message", {"type": "Incoming", "reply_to_message_id": context})
		)
		self.assertEqual((self.status(quotation), self.todos(quotation), self.sent), ("Open", [], []))

	def test_a_send_that_meta_refuses_keeps_the_answer(self):
		quotation = self.make_quote()
		context = self.follow_up(quotation)
		with patch(meta.UPSTREAM.format("whatsapp_message"), side_effect=RuntimeError):
			self.tap(context, "Change something")
		self.assertEqual(self.status(quotation), "Replied")
		self.assertEqual(len(self.todos(quotation)), 1)

	def test_the_chatbot_and_the_hub_are_told_the_message_is_ours_but_not_stop(self):
		quotation = self.make_quote()
		context = self.follow_up(quotation)
		incoming = frappe._dict(
			type="Incoming", content_type="button", message="Change something", reply_to_message_id=context
		)
		incoming["from"] = PHONE
		incoming.flags = frappe._dict()
		replies.before_insert(incoming)
		self.assertTrue(incoming.flags.ignore_chatbot and incoming.flags.handled_by_portal)
		incoming.update(content_type="text", message="STOP")
		self.assertFalse(replies.is_portal_reply(incoming))


class TestNotNow(ReplyCase):
	def tap_not_now(self, quotation) -> str:
		self.tap(self.follow_up(quotation), "Not now")
		(sent,) = self.sent
		self.list_payload = sent["interactive"]
		return frappe.db.get_value(
			"WhatsApp Message",
			{
				"type": "Outgoing",
				"content_type": "interactive",
				"label": ["like", f"Evergro quote %: {quotation.name}"],
			},
			"message_id",
			order_by="creation desc",
		)

	def test_the_list_holds_the_reasons_within_meta_limits(self):
		quotation = self.make_quote()
		self.tap_not_now(quotation)
		action = self.list_payload["action"]
		self.assertEqual(action["button"], "Choose a reason")
		self.assertEqual(action["sections"][0]["title"], "Main reason")
		rows = action["sections"][0]["rows"]
		self.assertEqual([row["id"] for row in rows], list(wording.REASONS))
		self.assertTrue(all(len(row["title"]) <= 24 and len(row["description"]) <= 72 for row in rows))
		self.assertLessEqual(len(action["button"]), 20)
		self.assertEqual(self.status(quotation), "Replied")

	def test_each_reason_declines_with_a_comment_and_its_own_reply(self):
		for reason in wording.REASONS:
			quotation = self.make_quote()
			context = self.tap_not_now(quotation)
			self.answer(meta.interactive(context, "list_reply", reason))
			self.assertEqual(self.status(quotation), "Lost", reason)
			self.assertEqual(
				frappe.db.get_value(
					"Quotation Lost Reason Detail", {"parent": quotation.name}, "lost_reason"
				),
				reason,
			)
			self.assertIn(f"Reason: {reason}", self.comments(quotation))
			(sent,) = self.sent
			if reason in wording.REASONS_TO_CHANGE:
				titles = [row["reply"]["title"] for row in sent["interactive"]["action"]["buttons"]]
				self.assertEqual(titles, ["Change my quote", "No, thank you"])
				self.assertTrue(all(len(title) <= 20 for title in titles))
			else:
				self.assertIn("open it again from your quote link until", self.texts()[0])

	def decline_and_get_reply(self, quotation, reason: str) -> str:
		self.answer(meta.interactive(self.tap_not_now(quotation), "list_reply", reason))
		return frappe.db.get_value(
			"WhatsApp Message",
			{"type": "Outgoing", "label": ["like", f"Evergro quote %: {quotation.name}"]},
			"message_id",
			order_by="creation desc",
		)

	def test_change_my_quote_reopens_it_and_starts_the_change(self):
		quotation = self.make_quote()
		context = self.decline_and_get_reply(quotation, "Too expensive")
		self.answer(meta.interactive(context, "button_reply", "change_quote"))
		self.assertEqual(self.status(quotation), "Replied")
		self.assertTrue(any("wants to change quote" in row.description for row in self.todos(quotation)))

	def test_no_thank_you_and_more_words_after_a_no(self):
		quotation = self.make_quote()
		context = self.decline_and_get_reply(quotation, "Wrong scope")
		self.answer(meta.interactive(context, "button_reply", "no_thanks"))
		self.assertIn("Thank you for your time", self.texts()[0])
		self.answer(meta.typed(context, "I wanted paving"))
		self.assertEqual(self.status(quotation), "Lost")
		self.assertIn("I wanted paving", self.todos(quotation)[-1].description)
		self.assertEqual(self.sent, [])


class TestTypedAnswers(ReplyCase):
	"""Most people type without swiping to reply."""

	def setUp(self):
		super().setUp()
		frappe.db.set_value("WhatsApp Flow", wording.FLOW_NAME, "status", "Draft")

	def ask(self, quotation=None):
		"""A quote whose customer tapped Change something, so we have asked."""
		quotation = quotation or self.make_quote()
		self.tap(self.follow_up(quotation), "Change something")
		return quotation

	def type(self, text: str, message_id: str | None = None) -> None:
		self.sent.clear()
		meta.post_webhook(PHONE, {"type": "text", "text": {"body": text}}, message_id)

	def changes(self, quotation) -> str:
		return " ".join(row.description for row in self.todos(quotation))

	def test_a_typed_answer_without_a_swipe_reaches_the_todo_once(self):
		quotation = self.ask()
		self.type("Every two weeks please")
		self.assertIn("I have your message", self.texts()[0])
		self.assertIn("Every two weeks please", self.changes(quotation))
		self.assertIn("Every two weeks please", self.comments(quotation))
		# We did not ask again, so ordinary chat is left alone
		self.type("And what about Saturdays")
		self.assertEqual(self.sent, [])
		self.assertNotIn("Saturdays", self.changes(quotation))

	def test_an_answer_counts_once_even_when_our_thanks_did_not_go(self):
		quotation = self.ask()
		with patch(meta.UPSTREAM.format("whatsapp_message"), side_effect=RuntimeError):
			self.type("Fridays")
		self.type("Saturdays")
		self.assertEqual(self.sent, [])
		self.assertNotIn("Saturdays", self.changes(quotation))

	def test_thanks_or_an_emoji_is_no_answer_and_the_question_stays_open(self):
		quotation = self.ask()
		for courtesy in ("Thanks!", "thank you \U0001f60a", "\U0001f44d"):
			self.type(courtesy)
			self.assertEqual(self.sent, [], courtesy)
		self.assertIn("see their message", self.changes(quotation))
		self.type("The back garden too")
		self.assertIn("The back garden too", self.changes(quotation))

	def test_stop_start_and_an_escalation_are_the_hubs(self):
		quotation = self.ask()
		for text in ("STOP", "start", "I have a complaint"):
			self.type(text)
			self.assertEqual(self.sent, [], text)
			self.assertNotIn(text, self.changes(quotation))

	def test_a_newer_message_from_anyone_ends_the_question(self):
		quotation = self.ask()
		frappe.get_doc(
			{
				"doctype": "WhatsApp Message",
				"type": "Outgoing",
				"to": "+27 82 555 0101",
				"content_type": "text",
				"message": "Staff here",
				"whatsapp_account": meta.ACCOUNT,
			}
		).insert(ignore_permissions=True)
		self.type("Fridays")
		self.assertEqual(self.sent, [])
		self.assertNotIn("Fridays", self.changes(quotation))

	def test_a_question_older_than_a_day_is_over(self):
		quotation = self.ask()
		yesterday = add_to_date(now_datetime(), hours=-25)
		frappe.db.sql("update `tabWhatsApp Message` set creation=%s where type='Outgoing'", yesterday)
		self.type("Fridays")
		self.assertNotIn("Fridays", self.changes(quotation))

	def test_a_supplier_or_staff_number_is_the_hubs(self):
		quotation = self.ask()
		self.is_staff.return_value = True
		self.type("Fridays")
		self.assertNotIn("Fridays", self.changes(quotation))

	def test_two_open_quotes_the_one_we_asked_about_last_gets_the_answer(self):
		first = self.ask()
		second = self.ask()
		self.type("Fridays")
		self.assertIn("Fridays", self.changes(second))
		self.assertNotIn("Fridays", self.changes(first))
		# A follow-up about one of them is newer than the question and asks nothing
		third = self.ask()
		self.follow_up(self.make_quote())
		self.type("Mondays")
		self.assertNotIn("Mondays", self.changes(third))

	def test_a_repeated_webhook_of_a_typed_answer_acts_once(self):
		quotation = self.ask()
		for _attempt in range(2):
			self.type("Fridays", "wamid.in.typed")
		self.assertEqual(self.changes(quotation).count("Fridays"), 1)

	def test_more_after_something_else_and_about_an_accepted_quote(self):
		quotation = self.make_quote()
		self.tap(self.follow_up(quotation), "Not now")
		context = frappe.db.get_value(
			"WhatsApp Message",
			{"type": "Outgoing", "content_type": "interactive"},
			"message_id",
			order_by="creation desc",
		)
		self.answer(meta.interactive(context, "list_reply", "Something else"))
		self.type("We are moving house")
		self.assertIn("We are moving house", self.todos(quotation)[-1].description)
		self.type("Anyway, about the gate")
		self.assertNotIn("about the gate", self.changes(quotation))

		accepted = self.make_quote()
		context = self.follow_up(accepted)
		accepted.db_set("status", "Ordered")
		self.tap(context, "Change something")
		self.type("Can the crew come earlier")
		self.assertIn("wrote on WhatsApp about quote", self.changes(accepted))
		self.assertIn("I have your message", self.texts()[0])

	def test_a_number_crm_knows_still_gets_its_answers(self):
		"""CRM rewrites the reference of every message of a contact's number."""
		if "crm" not in frappe.get_installed_apps():
			self.skipTest("Frappe CRM is not installed")
		contact = frappe.get_doc(
			{"doctype": "Contact", "first_name": "Thandi", "phone_nos": [{"phone": PHONE}]}
		)
		contact.phone_nos[0].is_primary_mobile_no = 1
		contact.insert(ignore_permissions=True)
		for doctype, filters in (
			("Contact Phone", {"parent": contact.name}),
			("Contact", {"name": contact.name}),
		):
			self.addCleanup(frappe.db.delete, doctype, filters)
		# Its own notice to agents asks for permission as the webhook's Guest and fails; not ours to test
		self.start(patch("crm.api.whatsapp.notify_agent"))
		quotation = self.ask()
		references = frappe.get_all(
			"WhatsApp Message",
			filters={"type": "Outgoing", "label": ["like", f"%{quotation.name}"]},
			pluck="reference_doctype",
		)
		self.assertIn("Contact", references)
		self.type("Fridays")
		self.assertIn("Fridays", self.changes(quotation))


class TestAnsweredStaysReplied(ReplyCase):
	def test_erpnext_working_the_status_out_again_keeps_replied(self):
		quotation = self.make_quote()
		self.tap(self.follow_up(quotation), "Change something")
		quotation = frappe.get_doc("Quotation", quotation.name)
		quotation.set_status(update=True)
		self.assertEqual(self.status(quotation), "Replied")
		quotation.save(ignore_permissions=True)
		self.assertEqual(self.status(quotation), "Replied")

	def test_a_cancelled_order_does_not_start_the_follow_ups_again(self):
		quotation = self.make_quote()
		self.tap(self.follow_up(quotation), "Change something")
		order = make_sales_order(quotation.name)
		order.delivery_date = nowdate()
		order.insert(ignore_permissions=True)
		order.submit()
		self.assertEqual(self.status(quotation), "Ordered")
		order.cancel()
		self.assertEqual(self.status(quotation), "Replied")

	def test_an_unanswered_quote_still_goes_back_to_open(self):
		quotation = self.make_quote()
		order = make_sales_order(quotation.name)
		order.delivery_date = nowdate()
		order.insert(ignore_permissions=True)
		order.submit()
		order.cancel()
		self.assertEqual(self.status(quotation), "Open")
