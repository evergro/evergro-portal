"""The contact form on the public website: a CRM Lead for the office, with the message as a note (spec 058).

Public by design. The caller is rate limited, a hidden field catches simple bots, and nothing here logs a name, a phone
number or a message."""

import frappe
from frappe import _
from frappe.utils import cint, escape_html, now_datetime, validate_email_address

from portal.services import lead_messages, referral_signup

LEAD_SOURCE = "Website contact form"
MAX_MESSAGE_LENGTH = 2000
MAX_NAME_LENGTH = 100
CONSENT_TEXT = "The visitor ticked the box allowing Evergro to contact them about this message."


class InvalidContactMessage(frappe.ValidationError):
	pass


def submit_message(details: dict) -> dict:
	"""Make or update the lead and add the message. A filled hidden field says "thanks" and stores nothing."""
	if (details.get("website") or "").strip():
		return {"ok": True}
	if not frappe.db.exists("DocType", "CRM Lead"):
		frappe.throw(_("We cannot take your message right now. Please phone us."), InvalidContactMessage)
	friend = get_valid_message(details)
	lead = referral_signup.find_lead(friend) or referral_signup.make_lead(friend, LEAD_SOURCE)
	referral_signup.add_note(lead, _("Website message"), get_note(friend["message"]))
	lead_messages.send_enquiry_received(lead)
	return {"ok": True}


def get_valid_message(details: dict) -> dict:
	name = (details.get("name") or "").strip()
	message = (details.get("message") or "").strip()
	if not name or len(name) > MAX_NAME_LENGTH:
		frappe.throw(_("Please tell us your name."), InvalidContactMessage)
	phone = referral_signup.get_local_mobile((details.get("phone") or "").strip())
	if not phone:
		frappe.throw(_("Enter a South African mobile number, like 082 123 4567."), InvalidContactMessage)
	email = (details.get("email") or "").strip()
	if not validate_email_address(email):
		frappe.throw(_("Enter a valid email address."), InvalidContactMessage)
	if not message or len(message) > MAX_MESSAGE_LENGTH:
		frappe.throw(_("Please write your message, up to 2000 characters."), InvalidContactMessage)
	if not cint(details.get("consent")):
		frappe.throw(_("Please tick the box so we may contact you."), InvalidContactMessage)
	return {"name": name, "phone": phone, "email": email, "message": message}


def get_note(message: str) -> str:
	lines = [message, f"Consent given {now_datetime():%Y-%m-%d %H:%M}: {CONSENT_TEXT}"]
	return "".join(f"<p>{escape_html(line)}</p>" for line in lines)
