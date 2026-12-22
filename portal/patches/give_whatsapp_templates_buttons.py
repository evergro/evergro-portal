"""Give the WhatsApp templates the portal made a header, lines, a footer and buttons (spec 068 Phase 3).

A template is rewritten only when its text still equals the text shipped before (spec 066) and it has no Meta id. One
staff edited, or one already submitted to Meta, stays as it is, and so does its Notification. Safe to run twice."""

import frappe

from portal.patches.rewrite_whatsapp_templates_in_one_voice import VOICE, get_voice_body
from portal.services.whatsapp import records, wording

# What the Notification read before: the name, the sentence and the link
OLD_FIELDS = ["custom_whatsapp_first_name", "custom_whatsapp_text", "custom_whatsapp_link"]


def execute():
	if not frappe.db.exists("DocType", records.NOTIFICATION):
		return
	for message in wording.MESSAGES:
		if message.name in VOICE and is_unedited(message.name):
			rewrite(message)


def is_unedited(name: str) -> bool:
	values = frappe.db.get_value(records.TEMPLATE, f"{name}-en", ["template", "id"], as_dict=True)
	return bool(values) and not values.id and values.template == get_voice_body(name)


def rewrite(message) -> None:
	record = records.get_record_name(message)
	frappe.db.set_value(records.TEMPLATE, record, records.get_template_values(message))
	frappe.db.delete("WhatsApp Button", {"parent": record, "parenttype": records.TEMPLATE})
	records.add_buttons(record, message)
	rewrite_notification(message)


def rewrite_notification(message) -> None:
	"""The body now takes two variables and the link goes to the button. Staff's switch stays."""
	name = records.get_notification_name(message)
	if not frappe.db.exists(records.NOTIFICATION, name):
		return
	notification = frappe.get_doc(records.NOTIFICATION, name)
	is_shipped = notification.template == records.get_record_name(message) and (
		[row.field_name for row in notification.fields] == OLD_FIELDS
	)
	if not is_shipped:
		return
	values = records.get_notification_values(message)
	if notification.condition != f'doc.type == "{message.kind}" and doc.custom_whatsapp_to':
		values.pop("condition")
	notification.update(values)
	notification.save(ignore_permissions=True)
