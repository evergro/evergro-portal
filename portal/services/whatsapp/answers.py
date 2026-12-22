"""What an answer about a quote changes: its status, the staff's ToDo and Comment, and the words we send back.

Any answer makes an Open quote Replied, a standard status of ERPNext. The email follow-ups and the WhatsApp ones both
take only Open quotes, so they stop without a new field. The quote page treats Replied as open."""

import frappe
from frappe import _
from frappe.utils import escape_html

from portal.services import message_blocks, quote_decline, quote_link
from portal.services.quote_follow_up import FOLLOW_UP_PREFIX, get_agent, get_quote_sender
from portal.services.whatsapp import send, wording

FLOW = "WhatsApp Flow"
MAX_NOTE = 500


class Answer:
	"""One incoming message about one quote."""

	def __init__(self, quotation, account: str):
		self.quotation = quotation
		self.account = account
		self.is_person = get_quote_sender(quotation)["isPerson"]

	@property
	def status(self) -> str:
		return quote_link.get_status(self.quotation)

	@property
	def is_expired(self) -> bool:
		return self.status in ("open", "closed") and quote_link.is_expired(self.quotation)

	@property
	def customer_name(self) -> str:
		return self.quotation.customer_name or self.quotation.party_name

	def say(self, pair: tuple, **values) -> str:
		values.setdefault("first", message_blocks.get_first_name(self.customer_name))
		values.setdefault("quote", self.quotation.name)
		return _(pair[0] if self.is_person else pair[1]).format(**values)

	def closed(self) -> list:
		return [send.get_text(self.say(wording.QUOTE_CLOSED), is_question=True)]

	def mark_answered(self) -> None:
		if self.quotation.status == "Open":
			self.quotation.db_set("status", "Replied")
		close_phone_todos(self.quotation.name)

	def want_change(self, is_reopening: bool = False) -> list:
		if is_reopening and self.status == "declined" and not quote_link.is_expired(self.quotation):
			quote_decline.reopen(self.quotation, _(wording.REOPEN_COMMENT))
		if self.is_expired:
			self.record_change()
			return [send.get_text(self.say(wording.QUOTE_EXPIRED), is_question=True)]
		if self.status != "open":
			return self.closed()
		self.mark_answered()
		self.record_change()
		return [self.get_change_question()]

	def get_change_question(self) -> dict:
		flow = frappe.db.get_value(
			FLOW,
			{
				"name": wording.FLOW_NAME,
				"status": "Published",
				"flow_id": ["is", "set"],
				"whatsapp_account": self.account,
			},
		)
		if not flow:
			return send.get_text(self.say(wording.QUESTION), is_question=True)
		return send.get_flow(
			self.say(wording.FORM_INTRO), flow, _(wording.FORM_BUTTON), _(wording.FORM_FOOTER)
		)

	def send_form(self, response: dict) -> list:
		if self.status != "open" and not self.is_expired:
			return self.closed()
		ticked = response.get("changes")
		changes = [key for key in wording.CHANGES if key in (ticked if isinstance(ticked, list) else [])]
		contact = response.get("contact") if response.get("contact") in wording.CONTACTS else "whatsapp"
		note = str(response.get("note") or "").strip()[:MAX_NOTE]
		if not self.is_expired:
			self.mark_answered()
		titles = [_(wording.CHANGES[key][0]).lower() for key in changes]
		self.record_change(", ".join(titles), note, _(wording.CONTACTS[contact][0]))
		named = ", ".join(_(wording.CHANGES[key][0]).lower() for key in changes if key != "other")
		template = wording.THANKS_FORM if named else wording.THANKS_FORM_OTHER
		text = self.say(template, changes=named, contact=_(wording.CONTACTS[contact][1]))
		return [send.get_text(text)]

	def say_words(self, words: str) -> list:
		"""Typed as a reply to one of our messages: more about a no, or what to change."""
		words = words.strip()[:MAX_NOTE]
		if not words:
			return []
		if self.status == "declined":
			self.record_more(words)
			return []
		if self.status != "open" and not self.is_expired:
			self.record_wrote(words)
		else:
			if not self.is_expired:
				self.mark_answered()
			self.record_change(note=words)
		return [send.get_text(self.say(wording.THANKS_TYPED))]

	def record_wrote(self, words: str) -> None:
		"""About a quote that is already accepted or closed: a person reads it."""
		text = _(wording.TODO_WROTE).format(
			customer=self.customer_name, quote=self.quotation.name, note=words
		)
		add_comment(self.quotation, text)
		add_todo(self.quotation, get_agent(self.quotation), escape_html(text))

	def not_now(self) -> list:
		if self.status != "open" or self.is_expired:
			return self.closed()
		self.mark_answered()
		rows = [
			{"id": reason, "title": reason, "description": _(wording.REASON_DESCRIPTIONS[reason])}
			for reason in quote_decline.REASONS
		]
		text = self.say(wording.REASON_QUESTION)
		return [send.get_list(text, rows, _(wording.REASON_BUTTON), _(wording.REASON_SECTION))]

	def give_reason(self, reason: str) -> list:
		if self.status != "open" or self.is_expired:
			return self.closed()
		close_phone_todos(self.quotation.name)
		quote_decline.decline(self.quotation, reason)
		add_comment(
			self.quotation,
			_(wording.DECLINE_COMMENT).format(
				customer=self.customer_name, quote=self.quotation.name, reason=_(reason)
			),
		)
		return [self.get_reason_reply(reason)]

	def get_reason_reply(self, reason: str) -> dict:
		is_plan = any(is_package(row.item_code) for row in self.quotation.items)
		smaller = _(wording.SMALLER_PLAN if is_plan else wording.SMALLER_ONCE)
		text = self.say(wording.REASON_REPLIES[reason], smaller=smaller)
		if reason in wording.REASONS_TO_CHANGE:
			buttons = [(key, _(title)) for key, title in (wording.CHANGE_MY_QUOTE, wording.NO_THANKS)]
			return send.get_buttons(text, buttons, is_question=True)
		if self.quotation.valid_till:
			until = message_blocks.get_date_text(self.quotation.valid_till)
			text = f"{text} {_(wording.OPEN_AGAIN).format(valid_until=until)}"
		# "Something else" asks them to type more
		return send.get_text(text, is_question=reason == wording.OTHER_REASON)

	def no_thanks(self) -> list:
		return [send.get_text(self.say(wording.NO_THANKS_REPLY))]

	def record_change(self, changes: str = "", note: str = "", contact: str = "") -> None:
		"""The ToDo of the person who made the quote, and the same words as a Comment on the quote."""
		agent = get_agent(self.quotation)
		is_maker = bool(agent) and agent == self.quotation.owner
		name, quote = self.customer_name, self.quotation.name
		parts = [
			_(wording.TODO_CHANGE_START[0 if is_maker else 1]).format(customer=name, quote=quote),
			_(wording.TODO_TO_CHANGE).format(changes=changes or _(wording.TODO_SEE_MESSAGE)),
			_(wording.TODO_IN_WORDS).format(note=note) if note else "",
			_(wording.TODO_REACH).format(contact=contact or _(wording.TODO_ON_WHATSAPP)),
			_(wording.TODO_CHANGE_END[0 if is_maker else 1]),
		]
		text = escape_html(" ".join(part for part in parts if part))
		# A first tap has no words yet, so only the ToDo says so
		if changes or note:
			add_comment(self.quotation, text, is_escaped=True)
		save_change_todo(self.quotation, agent, text, is_news=bool(changes or note))

	def record_more(self, words: str) -> None:
		text = self.say(wording.TODO_SAID_MORE, customer=self.customer_name, note=words)
		add_comment(self.quotation, text)
		add_todo(self.quotation, get_agent(self.quotation), escape_html(text))


def is_package(item_code: str) -> bool:
	from portal.services.offer_subscription import is_package

	return is_package(item_code)


def add_comment(quotation, text: str, is_escaped: bool = False) -> None:
	quotation.add_comment("Comment", text if is_escaped else escape_html(text))


def save_change_todo(quotation, agent: str | None, text: str, is_news: bool) -> None:
	"""One open change request per quote: later words are added to it, a second tap changes nothing."""
	open_todo = frappe.db.get_value(
		"ToDo",
		{
			"reference_type": "Quotation",
			"reference_name": quotation.name,
			"status": "Open",
			"description": ["like", "%WhatsApp and wants to change quote%"],
		},
		["name", "description"],
		as_dict=True,
		order_by="creation desc",
	)
	if not open_todo:
		add_todo(quotation, agent, text)
		return
	if is_news:
		todo = frappe.get_doc("ToDo", open_todo.name)
		# The first tap's ToDo only says to see the message; real words replace it, later ones follow
		is_waiting = (
			_(wording.TODO_SEE_MESSAGE) in todo.description and "In their words" not in todo.description
		)
		todo.description = text if is_waiting else f"{todo.description}<br>{text}"
		todo.save(ignore_permissions=True)


def add_todo(quotation, agent: str | None, text: str) -> None:
	if not agent:
		frappe.log_error(
			"Quote answer has no agent",
			_(
				"Set Quote follow-up agent in Evergro Portal Settings. Quotation {0} has the words as a comment."
			).format(quotation.name),
		)
		return
	frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": agent,
			"reference_type": "Quotation",
			"reference_name": quotation.name,
			"description": text,
			"assigned_by": "Administrator",
		}
	).insert(ignore_permissions=True)


def close_phone_todos(quotation: str) -> None:
	"""The customer answered, so nobody needs to phone about this quote."""
	for name in frappe.get_all(
		"ToDo",
		filters={
			"reference_type": "Quotation",
			"reference_name": quotation,
			"status": "Open",
			"description": ["like", f"{FOLLOW_UP_PREFIX}%"],
		},
		pluck="name",
		order_by="creation asc",
	):
		todo = frappe.get_doc("ToDo", name)
		todo.status = "Closed"
		todo.save(ignore_permissions=True)
