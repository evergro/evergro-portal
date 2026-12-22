"""What a WhatsApp message of a Notification Log carries (spec 061; the words and records are in `whatsapp/`, spec 068).

Each message is a WhatsApp Templates record and a WhatsApp Notification on the Notification Log that fires when a log of
its type is inserted. The Notification is disabled until the owner switches it on, and that switch is the only one. A
Notification Log gets the phone and the three values the template reads before it is inserted; the phone stays empty
when the customer opted out or has none, so nothing is sent."""

import frappe
from frappe import _
from frappe.utils import add_to_date, now_datetime, strip_html

from portal.services import message_blocks, notifications, quote_link, review_ask
from portal.services.customer_notifications import SETTING_KINDS
from portal.services.whatsapp import consent, links, records, wording

LOG = "Notification Log"
TEXT_LIMIT = 900
# Messages without an in-app kind: the log is written only to carry the WhatsApp (never shown in the bell)
EXTRA_KINDS = {
	"Welcome": "invoices",
	"New Login": None,
	"Password Changed": None,
	"Waitlist Joined": None,
	"Area Opened": None,
}
SECURITY_KINDS = ("New Login", "Password Changed")
# Logs of one event, one for each login, are written together; a later event of the same kind is told again
SAME_EVENT_MINUTES = 10


def normalise_phone(raw: str | None) -> str | None:
	"""Digits with the South African country code, or None when the number cannot be a mobile number."""
	digits = "".join(character for character in (raw or "") if character.isdigit())
	if digits.startswith("00"):
		digits = digits[2:]
	if digits.startswith("0") and len(digits) == 10:
		digits = "27" + digits[1:]
	return digits if 11 <= len(digits) <= 15 else None


def get_lead_phone(lead: str) -> str | None:
	return normalise_phone(frappe.db.get_value("Lead", lead, "mobile_no"))


def get_customer_phone(customer: str, user: str) -> str | None:
	return normalise_phone(frappe.db.get_value("Customer", customer, "mobile_no")) or normalise_phone(
		frappe.db.get_value("User", user, "mobile_no")
	)


def get_message_types() -> list[str]:
	return [message.kind for message in wording.MESSAGES]


def is_marketing(kind: str) -> bool:
	return any(message.kind == kind and message.category == "MARKETING" for message in wording.MESSAGES)


def get_text(log) -> str:
	"""One line: Meta refuses a new line in a template variable."""
	return " ".join(strip_html(log.email_content or log.subject or "").split())[:TEXT_LIMIT]


def is_whatsapp_allowed(customer: str, kind: str) -> bool:
	if kind in SECURITY_KINDS:
		return True
	setting = SETTING_KINDS.get(kind) or EXTRA_KINDS.get(kind)
	return not setting or notifications.is_message_allowed(customer, "WhatsApp", setting)


def set_whatsapp_fields(log, method=None) -> None:
	"""Notification Log before_insert, for the login of a customer. A log that already carries a phone is left as it is."""
	if log.type not in get_message_types() or log.get("custom_whatsapp_to"):
		return
	customer = frappe.db.get_value("Portal User", {"parenttype": "Customer", "user": log.for_user}, "parent")
	phone = customer and get_customer_phone(customer, log.for_user)
	if not (phone and is_whatsapp_allowed(customer, log.type)):
		return
	if is_marketing(log.type) and not consent.is_marketing_allowed(phone):
		return
	text = get_text(log)
	if has_message_for(log, text):
		return
	log.custom_whatsapp_to = phone
	log.custom_whatsapp_first_name = (frappe.db.get_value("User", log.for_user, "first_name") or "").split(
		" "
	)[0] or _("there")
	log.custom_whatsapp_text = text
	set_links(log, get_link(log))
	if log.type == "Visit Done":
		add_review_ask(log, customer, phone)


def get_link(log) -> str:
	"""Where the button goes. It is not always where the in-app message goes: the portal asks for a login."""
	if log.type == "Quote Sent" and log.document_type == "Quotation":
		return quote_link.get_quote_link(log.document_name)
	if log.type == "Welcome":
		from portal.services.welcome_email import get_login_url

		return get_login_url(frappe.db.get_value("User", log.for_user, "email"))
	return message_blocks.get_portal_link(log.link)


def set_links(log, link: str) -> None:
	log.custom_whatsapp_link = link
	log.custom_whatsapp_button_path = links.get_button_path(link)
	if log.type == "Quote Sent" and log.document_type == "Quotation":
		quotation = frappe.get_doc("Quotation", log.document_name)
		log.custom_whatsapp_attachment = links.get_document_url(quote_link.get_pdf_url(quotation))


def has_message_for(log, text: str) -> bool:
	"""One WhatsApp for an event, even when the customer has two logins."""
	since = add_to_date(now_datetime(), minutes=-SAME_EVENT_MINUTES)
	filters = {
		"type": log.type,
		"document_type": log.document_type,
		"document_name": log.document_name,
		"custom_whatsapp_text": text,
		"custom_whatsapp_to": ["is", "set"],
		"creation": [">", since],
	}
	return bool(log.document_name and frappe.db.exists(LOG, filters))


def add_review_ask(log, customer: str, phone: str) -> None:
	"""The visit-done message with the Google review button, when that message is switched on and this customer may be
	asked (spec 039). Meta counts it as marketing."""
	is_on = frappe.db.exists(
		records.NOTIFICATION, {"template": f"{wording.REVIEW_TEMPLATE}-en", "disabled": 0}
	)
	if not (is_on and consent.is_marketing_allowed(phone)):
		return
	if review_ask.get_review_link(customer, "WhatsApp", (log.document_type, log.document_name)):
		log.custom_whatsapp_template = wording.REVIEW_TEMPLATE


def send_to_user(kind: str, user: str, text: str, link: str, document: tuple[str, str]) -> None:
	"""A message with no in-app kind for a customer's login: the hook fills the phone and values."""
	insert_log(kind, user, text, link, document)


def send_to_lead(kind: str, lead: str, first_name: str, text: str, link: str) -> None:
	"""A lead has no login, so its log belongs to Guest. The lead consented on the form, so no switch is read."""
	phone = get_lead_phone(lead)
	if phone and (not is_marketing(kind) or consent.is_marketing_allowed(phone)):
		insert_log(kind, "Guest", text, link, ("Lead", lead), phone, first_name)


def insert_log(kind, user, text, link, document, phone=None, first_name=None) -> None:
	values = {
		"doctype": LOG,
		"for_user": user,
		"type": kind,
		"subject": kind,
		"email_content": text,
		"link": link,
		"document_type": document[0],
		"document_name": document[1],
	}
	if phone:
		values.update(
			custom_whatsapp_to=phone,
			custom_whatsapp_first_name=first_name,
			custom_whatsapp_text=" ".join(text.split())[:TEXT_LIMIT],
			custom_whatsapp_link=link,
			custom_whatsapp_button_path=links.get_button_path(link),
		)
	frappe.get_doc(values).insert(ignore_permissions=True)
