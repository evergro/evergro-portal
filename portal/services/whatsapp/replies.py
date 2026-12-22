"""An incoming WhatsApp Message that answers a message we sent about a quote (spec 068 Decision 10).

It acts only when the message replies to one of ours about that quote, and comes from the number we sent it to. The
customer's message is saved first: a fault here is logged and rolled back to the savepoint, never raised."""

import json

import frappe

from portal.services import quote_decline
from portal.services.whatsapp import answers, consent, send, wording

MESSAGE = "WhatsApp Message"
SAVEPOINT = "quote_answer"
CONTENT_TYPES = ("text", "button", "flow")


def before_insert(doc, method=None) -> None:
	"""Keeps the chatbot, which answers in after_insert, silent for a message that is ours to answer."""
	try:
		if is_portal_reply(doc):
			doc.flags.ignore_chatbot = True
			doc.flags.handled_by_portal = True
	except Exception as error:
		frappe.log_error(title="WhatsApp quote answer failed", message=type(error).__name__)


def is_portal_reply(doc) -> bool:
	"""Whether the portal answers this message, so a hub or a bot must not. Safe to ask at any time."""
	return bool(get_answered_quote(doc))


def get_answered_quote(doc) -> str | None:
	if doc.type != "Incoming" or doc.content_type not in CONTENT_TYPES or not doc.reply_to_message_id:
		return None
	if doc.content_type == "text" and consent.is_stop_or_start(doc.message):
		return None
	sent = frappe.db.get_value(
		MESSAGE,
		{"message_id": doc.reply_to_message_id, "type": "Outgoing"},
		["to", "reference_doctype", "reference_name", "label"],
		as_dict=True,
		order_by="creation asc",
	)
	if not sent or not is_same_number(doc.get("from"), sent.to):
		return None
	if sent.reference_doctype == "Quotation":
		return sent.reference_name if sent.label == send.LABEL else None
	return get_quote_of_log(sent.reference_name) if sent.reference_doctype == "Notification Log" else None


def is_same_number(first: str | None, second: str | None) -> bool:
	from portal.services.message_whatsapp import normalise_phone

	return bool(normalise_phone(first)) and normalise_phone(first) == normalise_phone(second)


def get_quote_of_log(name: str) -> str | None:
	log = frappe.db.get_value(
		"Notification Log", name, ["type", "document_type", "document_name"], as_dict=True
	)
	kinds = ["Quote Sent", *(wording.FOLLOW_UP_KIND.format(day) for day in wording.FOLLOW_UP_DAYS)]
	return log.document_name if log and log.document_type == "Quotation" and log.type in kinds else None


def after_insert(doc, method=None) -> None:
	try:
		quotation = get_answered_quote(doc)
		if not quotation:
			return
		frappe.db.savepoint(SAVEPOINT)
		try:
			messages = get_answer(doc, quotation)
		except Exception:
			frappe.db.rollback(save_point=SAVEPOINT)
			raise
		for fields in messages:
			send.deliver(doc, quotation, fields)
	except Exception as error:
		frappe.clear_messages()
		# The type only: a traceback could hold a number or the message
		frappe.log_error(title="WhatsApp quote answer failed", message=type(error).__name__)


def get_answer(doc, name: str) -> list:
	quotation = frappe.get_doc("Quotation", name)
	# Two deliveries at once wait here, so the second sees the first
	quote_decline.lock(quotation)
	if is_repeat(doc):
		return []
	answer = answers.Answer(quotation, doc.whatsapp_account)
	if doc.content_type == "flow":
		return answer.send_form(get_form(doc))
	if doc.content_type == "text":
		return answer.say_words(doc.message or "")
	return get_button_answer(answer, doc.message or "")


def get_button_answer(answer, pressed: str) -> list:
	"""A template's quick reply arrives as its label, our own buttons and list rows as their id."""
	if pressed == wording.CHANGE_LABEL:
		return answer.want_change()
	if pressed == wording.CHANGE_MY_QUOTE[0]:
		return answer.want_change(is_reopening=True)
	if pressed == wording.NOT_NOW_LABEL:
		return answer.not_now()
	if pressed == wording.NO_THANKS[0]:
		return answer.no_thanks()
	if pressed in quote_decline.REASONS:
		return answer.give_reason(pressed)
	return []


def get_form(doc) -> dict:
	response = doc.flow_response
	response = json.loads(response) if isinstance(response, str) else response
	return response if isinstance(response, dict) else {}


def is_repeat(doc) -> bool:
	"""Meta sends a webhook again when it thinks we missed it."""
	return bool(
		doc.message_id
		and frappe.db.get_value(
			MESSAGE,
			{"message_id": doc.message_id, "type": "Incoming", "name": ["!=", doc.name]},
			for_update=True,
			order_by="creation asc",
		)
	)
