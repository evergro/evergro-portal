"""The standard `frappe_whatsapp` records of each message: a template, its buttons and a Notification that ships off."""

import re

import frappe
from frappe import _

from portal.services import review_ask
from portal.services.whatsapp import links, wording

TEMPLATE = "WhatsApp Templates"
NOTIFICATION = "WhatsApp Notification"
LOG = "Notification Log"
FLOW = "WhatsApp Flow"
# The template's variables {{1}} to {{5}} are read from these, in this order
FIELDS = (
	"custom_whatsapp_first_name",
	"custom_whatsapp_text",
	"custom_whatsapp_value_3",
	"custom_whatsapp_value_4",
	"custom_whatsapp_value_5",
)
BUTTON_FIELD = "custom_whatsapp_button_path"
ATTACHMENT_FIELD = "custom_whatsapp_attachment"
DOCUMENT_NAME = "Quote.pdf"


def make_records() -> None:
	"""after_migrate. Adds what is missing and never changes a record that exists, so the owner's switch and edits stay."""
	if not frappe.db.exists("DocType", NOTIFICATION):
		return
	for message in wording.get_messages():
		if not has_addresses(message):
			continue
		make_template(message)
		if not frappe.db.exists(NOTIFICATION, get_notification_name(message)):
			make_notification(message)
	make_flow()


def has_addresses(message) -> bool:
	"""The review message needs the company's Google review address, which the button carries for good."""
	return all(button.url != "review" for button in message.buttons) or bool(review_ask.get_review_url())


def get_record_name(message) -> str:
	return f"{message.name}-en"


def get_notification_name(message) -> str:
	return message.notification or message.kind


def get_template_values(message) -> dict:
	header_type = "DOCUMENT" if message.has_document else ("TEXT" if message.header else "")
	return {
		"template": message.body,
		"header_type": header_type,
		"header": message.header,
		"footer": message.footer,
		"category": message.category,
		"sample_values": ",".join(message.samples),
	}


def make_template(message) -> str:
	record = get_record_name(message)
	if frappe.db.exists(TEMPLATE, record):
		return record
	# db_insert: inserting would submit the template to Meta, which the owner does by hand once the account is set up
	frappe.get_doc(
		{
			"doctype": TEMPLATE,
			"name": record,
			"template_name": message.name,
			"actual_name": message.name,
			"language": "en",
			"language_code": "en",
			**get_template_values(message),
		}
	).db_insert()
	add_buttons(record, message)
	return record


def add_buttons(record: str, message) -> None:
	for index, button in enumerate(message.buttons, 1):
		frappe.get_doc(
			{
				"doctype": "WhatsApp Button",
				"parent": record,
				"parenttype": TEMPLATE,
				"parentfield": "buttons",
				"idx": index,
				"button_label": button.label,
				**get_button_values(button),
			}
		).db_insert()


def get_button_values(button) -> dict:
	if button.url is None:
		return {"button_type": "Quick Reply"}
	values = {"button_type": "Visit Website", "url_type": "Static"}
	if button.url == "link":
		values.update(
			url_type="Dynamic",
			website_url=links.get_site_url() + "/{{1}}",
			example_url=links.get_site_url("portal"),
		)
	else:
		values["website_url"] = (
			review_ask.get_review_url() if button.url == "review" else links.get_site_url(button.url)
		)
	return values


def get_condition(message) -> str:
	if message.notification:
		return f'doc.custom_whatsapp_template == "{message.name}" and doc.custom_whatsapp_to'
	condition = f'doc.type == "{message.kind}" and doc.custom_whatsapp_to'
	# The variant with the review question replaces the plain one
	return condition + (" and not doc.custom_whatsapp_template" if message.kind == "Visit Done" else "")


def get_notification_values(message) -> dict:
	count = len(set(re.findall(r"\{\{\d\}\}", message.body)))
	has_link = any(button.url == "link" for button in message.buttons)
	return {
		"template": get_record_name(message),
		"field_name": "custom_whatsapp_to",
		"condition": get_condition(message),
		"fields": [{"field_name": field} for field in FIELDS[:count]],
		"button_fields": BUTTON_FIELD if has_link else None,
		"custom_attachment": int(message.has_document),
		"attach_from_field": ATTACHMENT_FIELD if message.has_document else None,
		"file_name": DOCUMENT_NAME if message.has_document else None,
	}


def make_notification(message) -> None:
	frappe.get_doc(
		{
			"doctype": NOTIFICATION,
			"notification_name": get_notification_name(message),
			"reference_doctype": LOG,
			"notification_type": "DocType Event",
			"doctype_event": "After Insert",
			"disabled": 1,
			**get_notification_values(message),
		}
	).insert(ignore_permissions=True)


def make_flow() -> None:
	"""The "change my quote" form as a local draft. Saving a WhatsApp Flow builds its JSON and sends nothing to Meta:
	the owner presses Create on WhatsApp and Publish. It needs a WhatsApp Account, so it waits for one."""
	if not frappe.db.exists("DocType", FLOW):
		return
	account = frappe.db.get_value("WhatsApp Account", {"is_default_outgoing": 1})
	if not account or frappe.db.exists(FLOW, wording.FLOW_NAME):
		return
	frappe.get_doc(get_flow_values(account)).insert(ignore_permissions=True)


def get_flow_values(account: str) -> dict:
	changes = [
		{"id": key, "title": title, "description": description}
		for key, (title, description) in wording.CHANGES.items()
	]
	contacts = [{"id": key, "title": title} for key, (title, _said) in wording.CONTACTS.items()]
	fields = (
		("TextHeading", "heading", wording.FLOW_HEADING, {}),
		(
			"CheckboxGroup",
			"changes",
			wording.CHANGES_LABEL,
			{"required": 1, "options": frappe.as_json(changes)},
		),
		("TextArea", "note", wording.NOTE_LABEL, {"helper_text": wording.NOTE_HELP}),
		(
			"RadioButtonsGroup",
			"contact",
			wording.CONTACT_LABEL,
			{"required": 1, "options": frappe.as_json(contacts)},
		),
		("Footer", "send", wording.SEND_LABEL, {}),
	)
	return {
		"doctype": FLOW,
		"flow_name": wording.FLOW_NAME,
		"whatsapp_account": account,
		"category": "OTHER",
		"status": "Draft",
		"data_api_version": "7.3",
		"flow_cta": wording.FORM_BUTTON,
		"screens": [{"screen_id": wording.FLOW_SCREEN, "screen_title": wording.FLOW_TITLE, "terminal": 1}],
		"fields": [
			{
				"screen": wording.FLOW_SCREEN,
				"field_type": field_type,
				"field_name": name,
				"label": label,
				"enabled": 1,
				**extra,
			}
			for field_type, name, label, extra in fields
		],
	}
