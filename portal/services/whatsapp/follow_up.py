"""The WhatsApp quote follow-ups, days 1, 3 and 7 after the quote date (spec 068 Decisions 8 and 9).

A daily job, because a WhatsApp Notification on the Quotation could not pick the number, sign with a person, keep the
opt-outs or send only once. It writes a Notification Log, and the WhatsApp Notification of the day and signer sends
from it, so that switch stays the owner's. The quotes are the ones the email follow-ups take: submitted, Open and no
subscription. An answered quote is Replied, so both stop."""

import frappe
from frappe import _
from frappe.utils import add_days, getdate

from portal.services import message_blocks, notifications, quote_link
from portal.services.quote_follow_up import get_quote_sender
from portal.services.whatsapp import consent, links, wording

LOG = "Notification Log"
NOTIFICATION = "WhatsApp Notification"


def send_quote_follow_ups() -> None:
	if not frappe.db.exists("DocType", NOTIFICATION) or not consent.has_stop_handling():
		return
	for day in wording.FOLLOW_UP_DAYS:
		for name in get_quotes_of_day(day):
			try:
				send_follow_up(frappe.get_doc("Quotation", name), day)
			except Exception:
				frappe.log_error(title="Quote follow-up WhatsApp failed", message=f"Quotation {name}")


def get_quotes_of_day(day: int) -> list[str]:
	return frappe.get_all(
		"Quotation",
		filters={
			"docstatus": 1,
			"status": "Open",
			"custom_subscription": ["is", "not set"],
			"transaction_date": add_days(getdate(), -day),
		},
		pluck="name",
		order_by="name asc",
	)


def send_follow_up(quotation, day: int) -> bool:
	"""True when a log was written, which sends the WhatsApp. One per quote and day, ever."""
	kind = wording.FOLLOW_UP_KIND.format(day)
	about = {"document_type": "Quotation", "document_name": quotation.name}
	if quote_link.is_expired(quotation) or frappe.db.exists(LOG, {"type": kind, **about}):
		return False
	sender = get_quote_sender(quotation)
	template = wording.get_follow_up_template(day, sender["isPerson"])
	if not is_switched_on(template):
		return False
	phone = get_quote_phone(quotation)
	if not phone or not is_allowed(quotation, phone):
		return False
	write_log(quotation, kind, template, phone, get_values(quotation, day, sender))
	return True


def is_switched_on(template: str) -> bool:
	return bool(frappe.db.exists(NOTIFICATION, {"template": f"{template}-en", "disabled": 0}))


def get_quote_phone(quotation) -> str | None:
	"""The quote's own contact, else the customer or lead."""
	from portal.services.message_whatsapp import normalise_phone

	doctype = quotation.quotation_to
	return normalise_phone(quotation.contact_mobile) or normalise_phone(
		frappe.db.get_value(doctype, quotation.party_name, "mobile_no")
	)


def is_allowed(quotation, phone: str) -> bool:
	"""The hub's STOP list, and for a customer the switch that also rules the Quote Sent message."""
	if not consent.is_marketing_allowed(phone):
		return False
	if quotation.quotation_to != "Customer":
		return True
	return notifications.is_message_allowed(quotation.party_name, "WhatsApp", "invoices")


def get_values(quotation, day: int, sender: dict) -> list[str]:
	"""The template's variables in order; the team's templates have no name of a person."""
	first = message_blocks.get_first_name(quotation.customer_name or quotation.party_name)
	place = message_blocks.get_place_word(quotation.customer_group)
	if day == 1:
		rest = [message_blocks.get_date_text(quotation.transaction_date), place]
	elif day == 3:
		rest = [message_blocks.get_money(quotation.grand_total)]
	else:
		valid = message_blocks.get_date_text(quotation.valid_till) or wording.NO_VALID_TILL
		rest = [quotation.name, place, valid]
	return [first, *([sender["name"]] if sender["isPerson"] else []), *rest]


def write_log(quotation, kind: str, template: str, phone: str, values: list[str]) -> None:
	from portal.services.whatsapp.records import FIELDS

	frappe.get_doc(
		{
			"doctype": LOG,
			"for_user": "Guest",
			"type": kind,
			"subject": kind,
			"email_content": _("Quote follow-up for {0}").format(quotation.name),
			"document_type": "Quotation",
			"document_name": quotation.name,
			"custom_whatsapp_to": phone,
			"custom_whatsapp_template": template,
			"custom_whatsapp_button_path": links.get_button_path(quote_link.get_quote_link(quotation.name)),
			**dict(zip(FIELDS, values, strict=False)),
		}
	).insert(ignore_permissions=True)
