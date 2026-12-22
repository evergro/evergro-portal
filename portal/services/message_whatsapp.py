"""WhatsApp messages as standard `frappe_whatsapp` records (spec 061, 2026-12-18).

Each message is a WhatsApp Templates record and a WhatsApp Notification on the Notification Log that fires when a log of
its type is inserted. The Notification is disabled until the owner switches it on, and that switch is the only one. A
Notification Log gets the phone and the three values the template reads before it is inserted; the phone stays empty
when the customer opted out or has none, so nothing is sent."""

import frappe
from frappe import _
from frappe.utils import getdate, strip_html

from portal.services import message_blocks, notifications
from portal.services.customer_notifications import SETTING_KINDS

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
# (kind, template name, category, intro, label before the link, closing words); the body is
# "Hi {{1}}, <intro> {{2}} <label> {{3}} <closing>" and never ends in a variable, which Meta rejects
MESSAGES = (
	(
		"Welcome",
		"welcome",
		"UTILITY",
		"welcome to Evergro Landscapers.",
		"Your portal:",
		"We are glad to have you with us.",
	),
	(
		"Quote Sent",
		"quote_sent",
		"UTILITY",
		"here is your Evergro quote.",
		"View it here:",
		"You do not need to log in.",
	),
	(
		"Visit Tomorrow",
		"visit_tomorrow",
		"UTILITY",
		"a reminder from Evergro Landscapers.",
		"Need to skip it?",
		"See you then.",
	),
	("Visit Done", "visit_done", "UTILITY", "today's visit is done.", "Photos and notes:", "Thank you."),
	(
		"Visit Moved",
		"visit_moved",
		"UTILITY",
		"there is a change to your visit.",
		"Your schedule:",
		"Thank you.",
	),
	(
		"Visit Skipped",
		"visit_skipped",
		"UTILITY",
		"we have skipped a visit for you.",
		"Your schedule:",
		"Thank you.",
	),
	(
		"Invoice Issued",
		"payment_link",
		"UTILITY",
		"your Evergro invoice is ready.",
		"View or pay it here:",
		"Thank you.",
	),
	(
		"Payment Received",
		"payment_received",
		"UTILITY",
		"thank you for your payment.",
		"Your payments:",
		"Thank you.",
	),
	(
		"Payment Failed",
		"payment_failed",
		"UTILITY",
		"your card payment did not go through.",
		"Pay here:",
		"If you have already paid, thank you.",
	),
	(
		"Card Expiring",
		"card_expiring",
		"UTILITY",
		"your card is about to expire.",
		"Update it here:",
		"Thank you.",
	),
	("Plan Changed", "plan_changed", "UTILITY", "your plan has changed.", "Your plan:", "Thank you."),
	("Plan Paused", "plan_paused", "UTILITY", "your plan is paused.", "Your plan:", "Thank you."),
	(
		"Plan Resume Reminder",
		"plan_resume_reminder",
		"UTILITY",
		"your pause ends soon.",
		"Confirm the date here:",
		"Thank you.",
	),
	(
		"Waitlist Joined",
		"waitlist_joined",
		"UTILITY",
		"you are on the Evergro waitlist.",
		"Your link to share:",
		"We will message you when we start in your area.",
	),
	(
		"Area Opened",
		"area_opened",
		"MARKETING",
		"good news from Evergro Landscapers.",
		"See your price:",
		"Reply STOP to stop offers.",
	),
	(
		"New Login",
		"security_new_device",
		"UTILITY",
		"someone just logged in to your Evergro portal from a new device.",
		"If it was not you, reset your password here:",
		"and call us.",
	),
	(
		"Password Changed",
		"security_password_changed",
		"UTILITY",
		"the password for your Evergro portal was just changed.",
		"If it was not you, reset it here:",
		"and call us.",
	),
)
FIELDS = ("custom_whatsapp_first_name", "custom_whatsapp_text", "custom_whatsapp_link")
SAMPLES = "Thandi, Your visit is on Monday 4 May., https://example.com/portal"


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
	return [row[0] for row in MESSAGES]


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
	if has_message_for(log) or is_late_visit_done(log):
		return
	customer = frappe.db.get_value("Portal User", {"parenttype": "Customer", "user": log.for_user}, "parent")
	phone = customer and get_customer_phone(customer, log.for_user)
	if not (phone and is_whatsapp_allowed(customer, log.type)):
		return
	text = get_text(log)
	if log.type == "Visit Done":
		text = add_review_ask(text, customer, log)
	log.custom_whatsapp_to = phone
	log.custom_whatsapp_first_name = (frappe.db.get_value("User", log.for_user, "first_name") or "").split(
		" "
	)[0] or _("there")
	log.custom_whatsapp_text = text
	log.custom_whatsapp_link = message_blocks.get_portal_link(log.link)


def is_late_visit_done(log) -> bool:
	"""The template says "today's visit is done", so a visit closed the next day gets no WhatsApp (spec 072)."""
	if log.type != "Visit Done" or log.document_type != "Service Visit":
		return False
	day = frappe.db.get_value("Service Visit", log.document_name, "scheduled_date")
	return bool(day and getdate(day) < getdate())


def has_message_for(log) -> bool:
	"""One WhatsApp for an event, even when the customer has two logins."""
	filters = {"type": log.type, "document_type": log.document_type, "document_name": log.document_name}
	return bool(log.document_name and frappe.db.exists(LOG, {**filters, "custom_whatsapp_to": ["is", "set"]}))


def add_review_ask(text: str, customer: str, log) -> str:
	"""The Google review ask goes into the visit-done message when this customer may be asked (spec 039)."""
	from portal.services import review_ask

	url = review_ask.get_review_link(customer, "WhatsApp", (log.document_type, log.document_name))
	return f"{text} {_('How did we do? Rate us on Google: {0}').format(url)}"[:TEXT_LIMIT] if url else text


def send_to_user(kind: str, user: str, text: str, link: str, document: tuple[str, str]) -> None:
	"""A message with no in-app kind for a customer's login: the hook fills the phone and values."""
	insert_log(kind, user, text, link, document)


def send_to_lead(kind: str, lead: str, first_name: str, text: str, link: str) -> None:
	"""A lead has no login, so its log belongs to Guest. The lead consented on the form, so no switch is read."""
	phone = get_lead_phone(lead)
	if phone:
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
		)
	frappe.get_doc(values).insert(ignore_permissions=True)


def make_records() -> None:
	"""after_migrate. Adds what is missing and never changes a record that exists, so the owner's switch and edits stay."""
	if not frappe.db.exists("DocType", "WhatsApp Notification"):
		return
	for kind, name, category, intro, label, closing in MESSAGES:
		template = make_template(
			name, category, f"Hi {{{{1}}}}, {intro} {{{{2}}}} {label} {{{{3}}}} {closing}"
		)
		if not frappe.db.exists("WhatsApp Notification", kind):
			make_notification(kind, template)


def make_template(name: str, category: str, body: str) -> str:
	record = f"{name}-en"
	if not frappe.db.exists("WhatsApp Templates", record):
		# db_insert: inserting would submit the template to Meta, which the owner does by hand once the account is set up
		frappe.get_doc(
			{
				"doctype": "WhatsApp Templates",
				"name": record,
				"template_name": name,
				"actual_name": name,
				"template": body,
				"language": "en",
				"language_code": "en",
				"category": category,
				"sample_values": SAMPLES,
			}
		).db_insert()
	return record


def make_notification(kind: str, template: str) -> None:
	frappe.get_doc(
		{
			"doctype": "WhatsApp Notification",
			"notification_name": kind,
			"reference_doctype": LOG,
			"notification_type": "DocType Event",
			"doctype_event": "After Insert",
			"disabled": 1,
			"template": template,
			"field_name": "custom_whatsapp_to",
			"condition": f'doc.type == "{kind}" and doc.custom_whatsapp_to',
			"fields": [{"field_name": field} for field in FIELDS],
		}
	).insert(ignore_permissions=True)
