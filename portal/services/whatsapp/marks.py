"""Which quote a message of ours is about, kept in the message's `label`.

Not in `reference_doctype` and `reference_name`: Frappe CRM rewrites those on every WhatsApp Message of a number it
knows. The mark also says whether the message asked the customer to type an answer."""

import re

import frappe

MESSAGE = "WhatsApp Message"
SENT, ANSWER, QUESTION = "sent", "answer", "question"
MARK = re.compile(rf"^Evergro quote ({SENT}|{ANSWER}|{QUESTION}): (.+)$")


def get_label(kind: str, quotation: str) -> str:
	return f"Evergro quote {kind}: {quotation}"


def read_label(label: str | None) -> tuple[str, str] | None:
	"""(kind, quotation) of a message we marked."""
	found = MARK.match(label or "")
	return (found[1], found[2]) if found else None


def mark_template(doc) -> None:
	"""Outgoing, before insert: a quote template still names the Notification Log it came from."""
	if read_label(doc.label) or doc.reference_doctype != "Notification Log":
		return
	quotation = get_quote_of_log(doc.reference_name)
	if quotation:
		doc.label = get_label(SENT, quotation)


def get_quote_of_log(name: str) -> str | None:
	from portal.services.whatsapp import wording

	log = frappe.db.get_value(
		"Notification Log", name, ["type", "document_type", "document_name"], as_dict=True
	)
	kinds = ["Quote Sent", *(wording.FOLLOW_UP_KIND.format(day) for day in wording.FOLLOW_UP_DAYS)]
	return log.document_name if log and log.document_type == "Quotation" and log.type in kinds else None


def has_answered(quotation: str) -> bool:
	"""Whether we ever answered this customer about this quote, so they had answered us."""
	if not frappe.db.exists("DocType", MESSAGE):
		return False
	labels = [get_label(kind, quotation) for kind in (ANSWER, QUESTION)]
	return bool(frappe.db.exists(MESSAGE, {"type": "Outgoing", "label": ["in", labels]}))
