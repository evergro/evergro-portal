"""Whether an incoming WhatsApp message answers us about a quote.

Either it replies to a message of ours (a tap, or a swipe), or it is plain text while the newest message we sent that
number asked for typed words. Both only from the number we sent to."""

import unicodedata
from typing import NamedTuple

import frappe
from frappe.utils import add_to_date, now_datetime

from portal.services.whatsapp import consent, marks

CONTENT_TYPES = ("text", "button", "flow")
ANSWER_HOURS = 24
# Thanks alone is no answer: nothing is done with it and the question stays open
THANKS = frozenset(
	(
		"thanks",
		"thank you",
		"thank u",
		"thanx",
		"thx",
		"ta",
		"dankie",
		"ok thanks",
		"okay thanks",
		"ok thank you",
		"okay thank you",
		"great thanks",
		"cool thanks",
		"thanks so much",
		"thank you so much",
		"thanks a lot",
	)
)


class Found(NamedTuple):
	quotation: str
	# The message that asked for typed words, which this one answers
	question: str | None = None
	is_swiped: bool = True
	# Thanks or only emoji: ours to leave unanswered
	is_courtesy: bool = False


def find_answer(doc) -> Found | None:
	if doc.type != "Incoming" or doc.content_type not in CONTENT_TYPES:
		return None
	is_text = doc.content_type == "text"
	text = (doc.message or "").strip()
	# STOP, a complaint or a request for a person is the hub's to handle
	if is_text and (not text or consent.is_stop_or_start(text) or consent.is_for_a_person(text)):
		return None
	if doc.reply_to_message_id:
		found = find_replied(doc)
	else:
		found = find_typed(doc) if is_text else None
	return found._replace(is_courtesy=True) if found and is_text and is_courtesy(text) else found


def find_replied(doc) -> Found | None:
	sent = frappe.db.get_value(
		marks.MESSAGE,
		{"message_id": doc.reply_to_message_id, "type": "Outgoing"},
		["name", "to", "label"],
		as_dict=True,
		order_by="creation asc",
	)
	if not sent or not is_same_number(doc.get("from"), sent.to):
		return None
	mark = marks.read_label(sent.label)
	if not mark:
		return None
	kind, quotation = mark
	return Found(quotation, sent.name if kind == marks.QUESTION else None)


def find_typed(doc) -> Found | None:
	newest = get_newest_outgoing(doc.get("from"), doc.whatsapp_account)
	mark = newest and marks.read_label(newest.label)
	if not mark or mark[0] != marks.QUESTION or consent.is_supplier_or_staff(doc.get("from")):
		return None
	return Found(mark[1], newest.name, is_swiped=False)


def get_newest_outgoing(sender: str | None, account: str | None):
	"""The last thing anyone here sent this number in the past day: us, staff or a bot."""
	digits = get_digits(sender)
	if not digits:
		return None
	rows = frappe.get_all(
		marks.MESSAGE,
		filters={
			"type": "Outgoing",
			"whatsapp_account": account,
			"creation": [">", add_to_date(now_datetime(), hours=-ANSWER_HOURS)],
			# Staff may type a number with spaces; its last digits stay together
			"to": ["like", f"%{digits[-4:]}"],
		},
		fields=["name", "to", "label"],
		order_by="creation desc",
	)
	return next((row for row in rows if get_digits(row.to) == digits), None)


def get_digits(number: str | None) -> str | None:
	from portal.services.message_whatsapp import normalise_phone

	return normalise_phone(number)


def is_same_number(first: str | None, second: str | None) -> bool:
	return bool(get_digits(first)) and get_digits(first) == get_digits(second)


def is_courtesy(text: str) -> bool:
	symbols = ("So", "Sk", "Mn", "Me", "Cf", "Zs", "Cc", "Po")
	if all(unicodedata.category(character) in symbols for character in text):
		return True
	words = "".join(character for character in text.lower() if character.isalnum() or character.isspace())
	return " ".join(words.split()) in THANKS
