"""Our answers to a customer's tap: ordinary messages inside the 24 hours the tap opens."""

import frappe

from portal.services.whatsapp import marks


def get_text(text: str, is_question: bool = False) -> dict:
	"""`is_question`: we asked for typed words, so the next plain text answers it."""
	return {"content_type": "text", "message": text, "is_question": is_question}


def get_buttons(text: str, buttons, is_question: bool = False) -> dict:
	rows = [{"id": key, "title": title} for key, title in buttons]
	fields = {"content_type": "interactive", "message": text, "buttons": frappe.as_json(rows)}
	return {**fields, "is_question": is_question}


def get_list(text: str, rows: list[dict], button: str, section: str) -> dict:
	fields = {"content_type": "interactive", "message": text, "buttons": frappe.as_json(rows)}
	return {**fields, "labels": {"button": button, "section": section}}


def get_flow(text: str, flow: str, button: str, footer: str) -> dict:
	fields = {"content_type": "flow", "message": text, "flow": flow, "flow_cta": button}
	return {**fields, "labels": {"footer": footer}, "is_question": True}


def deliver(incoming, quotation: str, fields: dict) -> None:
	"""A send that Meta refuses is logged; the customer's message and what we did with it stay."""
	fields = dict(fields)
	labels = fields.pop("labels", None)
	kind = marks.QUESTION if fields.pop("is_question", False) else marks.ANSWER
	try:
		message = frappe.get_doc(
			{
				"doctype": marks.MESSAGE,
				"type": "Outgoing",
				"to": incoming.get("from"),
				"whatsapp_account": incoming.whatsapp_account,
				"reference_doctype": "Quotation",
				"reference_name": quotation,
				"label": marks.get_label(kind, quotation),
				**fields,
			}
		)
		message.flags.ignore_chatbot = True
		if labels:
			add_labels(message, labels)
		message.insert(ignore_permissions=True)
	except Exception as error:
		frappe.clear_messages()
		frappe.log_error(
			title="WhatsApp answer not sent", message=f"Quotation {quotation}: {type(error).__name__}"
		)


def add_labels(message, labels: dict) -> None:
	"""`frappe_whatsapp` writes "Select Option" and "Options" on a list and no footer on a form; ours replace them just
	before the message leaves."""
	post = message.notify

	def post_with_labels(data: dict):
		interactive = data["interactive"]
		if interactive["type"] == "list":
			interactive["action"]["button"] = labels["button"]
			interactive["action"]["sections"][0]["title"] = labels["section"]
		if "footer" in labels:
			interactive["footer"] = {"text": labels["footer"]}
		return post(data)

	message.notify = post_with_labels
