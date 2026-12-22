"""An incoming WhatsApp Message that answers us about a quote (spec 068 Decision 10).

The customer's message is saved first: a fault here is logged and rolled back to the savepoint, never raised."""

import json

import frappe

from portal.services import quote_decline
from portal.services.whatsapp import answers, incoming, marks, send, wording

SAVEPOINT = "quote_answer"


def before_insert(doc, method=None) -> None:
	"""Marks our own quote templates, and keeps the chatbot, which answers in after_insert, silent for a message
	that is ours to answer."""
	try:
		if doc.type == "Outgoing":
			marks.mark_template(doc)
			return
		found = incoming.find_answer(doc)
		if found:
			doc.flags.ignore_chatbot = True
			doc.flags.handled_by_portal = True
			# Kept: by after_insert another message may have gone out
			doc.flags.portal_answer = found
	except Exception as error:
		frappe.log_error(title="WhatsApp quote answer failed", message=type(error).__name__)


def is_portal_reply(doc) -> bool:
	"""Whether the portal deals with this message, so a hub or a bot must not. Safe to ask before it is saved."""
	return bool(incoming.find_answer(doc))


def after_insert(doc, method=None) -> None:
	try:
		found = doc.flags.portal_answer
		if not found or found.is_courtesy:
			return
		frappe.db.savepoint(SAVEPOINT)
		try:
			messages = get_answer(doc, found)
		except Exception:
			frappe.db.rollback(save_point=SAVEPOINT)
			raise
		for fields in messages:
			send.deliver(doc, found.quotation, fields)
	except Exception as error:
		frappe.clear_messages()
		# The type only: a traceback could hold a number or the message
		frappe.log_error(title="WhatsApp quote answer failed", message=type(error).__name__)


def get_answer(doc, found) -> list:
	quotation = frappe.get_doc("Quotation", found.quotation)
	# Two deliveries at once wait here, so the second sees the first
	quote_decline.lock(quotation)
	if is_repeat(doc):
		return []
	answer = answers.Answer(quotation, doc.whatsapp_account)
	if doc.content_type == "flow":
		return answer.send_form(get_form(doc))
	if doc.content_type == "text":
		# A question takes one typed answer
		if found.question and not use_question(found) and not found.is_swiped:
			return []
		return answer.say_words(doc.message or "")
	return get_button_answer(answer, doc.message or "")


def use_question(found) -> bool:
	"""False when another message took the answer first."""
	label = frappe.db.get_value(marks.MESSAGE, found.question, "label", for_update=True)
	if label != marks.get_label(marks.QUESTION, found.quotation):
		return False
	answered = marks.get_label(marks.ANSWER, found.quotation)
	frappe.db.set_value(marks.MESSAGE, found.question, "label", answered, update_modified=False)
	return True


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
			marks.MESSAGE,
			{"message_id": doc.message_id, "type": "Incoming", "name": ["!=", doc.name]},
			for_update=True,
			order_by="creation asc",
		)
	)
