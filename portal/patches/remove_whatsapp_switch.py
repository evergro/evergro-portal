import frappe

from portal.patches.remove_records import delete_settings


def execute():
	"""WhatsApp has no master switch, quiet hours or queue any more: each message is a WhatsApp Notification that ships
	disabled (spec 061, 2026-12-18)."""
	delete_settings(["whatsapp_enabled", "whatsapp_send_from", "whatsapp_send_until"])
	subjects = ["WhatsApp dry run", "WhatsApp queued", "WhatsApp sent", "WhatsApp failed"]
	frappe.db.delete("Comment", {"comment_type": "Info", "subject": ["in", subjects]})
