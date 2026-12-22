"""Move the 18 WhatsApp templates the portal made to the voice of spec 066 (none was submitted to Meta yet).

A template is rewritten only when its text still equals the text shipped before. One staff edited is left alone.
`service_paused` is now `plan_paused`, and `service_cancelled` goes with the customer's Cancel. Safe to run twice."""

import frappe

from portal.services import message_whatsapp

TEMPLATE = "WhatsApp Templates"
NOTIFICATION = "WhatsApp Notification"
# (template name, intro, label, closing) as shipped before spec 066
OLD = {
	"welcome": ("welcome to Evergro.", "Your account:", "We are glad to have you."),
	"quote_sent": ("your quote is ready.", "See it here:", "Thank you."),
	"visit_tomorrow": ("a reminder from Evergro.", "More here:", "See you then."),
	"visit_done": ("your visit is done.", "Details:", "Thank you."),
	"visit_moved": ("your visit has moved.", "Your schedule:", "Thank you."),
	"visit_skipped": ("your visit is skipped.", "Your schedule:", "Thank you."),
	"payment_link": ("your invoice is ready.", "Pay here:", "Thank you."),
	"payment_received": ("we received your payment.", "Receipt:", "Thank you."),
	"payment_failed": ("your payment did not go through.", "Fix it here:", "Thank you."),
	"card_expiring": ("your card is about to expire.", "Update it here:", "Thank you."),
	"plan_changed": ("your plan has changed.", "Your plan:", "Thank you."),
	"service_paused": ("your pause is confirmed.", "Your plan:", "Thank you."),
	"service_cancelled": ("your plan is cancelled.", "Your plan:", "Thank you."),
	"plan_resume_reminder": ("your pause ends soon.", "Your plan:", "Thank you."),
	"waitlist_joined": ("you are on our waiting list.", "Share it:", "Thank you."),
	"area_opened": ("we now visit your area.", "Your price:", "Thank you."),
	"security_new_device": ("a new device logged in.", "Secure it:", "Evergro"),
	"security_password_changed": ("your password changed.", "Secure it:", "Evergro"),
}
RENAMED = {"service_paused": "plan_paused"}
REMOVED = ("service_cancelled",)


def get_old_body(name: str) -> str:
	intro, label, closing = OLD[name]
	return f"Hi {{{{1}}}}, {intro} {{{{2}}}} {label} {{{{3}}}} {closing}"


def is_unedited(name: str) -> bool:
	record = f"{name}-en"
	return bool(frappe.db.exists(TEMPLATE, record)) and (
		frappe.db.get_value(TEMPLATE, record, "template") == get_old_body(name)
	)


def get_new_messages() -> dict:
	return {
		name: (kind, category, intro, label, closing)
		for kind, name, category, intro, label, closing in message_whatsapp.MESSAGES
	}


def rewrite(name: str, messages: dict) -> None:
	target = RENAMED.get(name, name)
	_kind, category, intro, label, closing = messages[target]
	body = f"Hi {{{{1}}}}, {intro} {{{{2}}}} {label} {{{{3}}}} {closing}"
	record = f"{name}-en"
	if target == name:
		frappe.db.set_value(TEMPLATE, record, {"template": body, "category": category})
		return
	new_record = message_whatsapp.make_template(target, category, body)
	frappe.db.set_value(NOTIFICATION, {"template": record}, "template", new_record)
	frappe.db.delete(TEMPLATE, {"name": record})


def remove(name: str) -> None:
	record = f"{name}-en"
	frappe.db.delete(NOTIFICATION, {"template": record})
	frappe.db.delete(TEMPLATE, {"name": record})


def execute():
	if not frappe.db.exists("DocType", NOTIFICATION):
		return
	messages = get_new_messages()
	for name in OLD:
		if not is_unedited(name):
			continue
		if name in REMOVED:
			remove(name)
		else:
			rewrite(name, messages)
