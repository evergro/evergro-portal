"""Telling waitlisted people that a Route Zone now covers them (spec 061, Phase 4).

Saving a zone never sends anything (spec 027 Decision 11). Staff open the zone, read the preview of who would hear from
us and press Approve. Each person gets the Area Opened email and WhatsApp with a resume link, once for each zone."""

import json

import frappe
from frappe import _
from frappe.utils import get_url
from frappe_paystack.utils.recorded_email import send_recorded_email

from portal.services import lead_messages, message_whatsapp, offers, resume_link, waitlist

LEAD = "Lead"
TEMPLATE = "Area Opened"
SENT = "Area opened sent"


def get_zone_leads(zone: str) -> list[str]:
	"""The Waitlist leads with a pin inside the active zone, for a zone that has a boundary."""
	doc = frappe.get_doc("Route Zone", zone)
	if not doc.is_active or not doc.boundary:
		return []
	return waitlist.get_waiting_inside(json.loads(doc.boundary))


def has_been_told(lead: str, zone: str) -> bool:
	return bool(
		frappe.db.exists(
			"Comment",
			{
				"reference_doctype": LEAD,
				"reference_name": lead,
				"comment_type": "Info",
				"subject": SENT,
				"content": zone,
			},
		)
	)


def get_person_key(doc) -> str:
	"""One value for one person, whichever of their leads it is: the phone number, else the email, else the lead."""
	return message_whatsapp.get_lead_phone(doc.name) or (doc.email_id or "").lower() or doc.name


def get_preview(zone: str) -> list[dict]:
	"""Who would be told: name, suburb and the channels each person has, and whether this zone told them already."""
	rows = []
	seen = set()
	for lead in get_zone_leads(zone):
		doc = frappe.get_doc(LEAD, lead)
		person = get_person_key(doc)
		if person in seen:
			continue
		seen.add(person)
		address = resume_link.get_property(lead)
		rows.append(
			{
				"lead": lead,
				"name": " ".join(filter(None, (doc.first_name, doc.last_name))),
				"suburb": (address.address_line2 if address else "") or "",
				"channels": [
					channel
					for channel, value in (
						("Email", doc.email_id),
						("WhatsApp", message_whatsapp.get_lead_phone(lead)),
					)
					if value
				],
				"isDone": has_been_told(lead, zone),
			}
		)
	return rows


def approve(zone: str, leads: list[str]) -> dict:
	"""Sends to the approved leads that are still in the preview and not yet told. The zone's own ToDo is then closed."""
	if not isinstance(leads, list):
		frappe.throw(_("Choose who to send to."))
	previewed = {row["lead"]: row for row in get_preview(zone) if not row["isDone"]}
	chosen = [lead for lead in leads if lead in previewed]
	for lead in chosen:
		send_to_lead(lead, zone)
		record_duplicates_sent(lead, zone)
	close_todos(zone)
	return {"sent": len(chosen), "skipped": len(leads) - len(chosen)}


def record_duplicates_sent(lead: str, zone: str) -> None:
	"""A second lead of the same person is marked told too, so the person hears from us once."""
	person = get_person_key(frappe.get_doc(LEAD, lead))
	for other in get_zone_leads(zone):
		if other != lead and get_person_key(frappe.get_doc(LEAD, other)) == person:
			record_sent(other, zone)


def send_to_lead(lead: str, zone: str) -> None:
	"""Marks the lead told first, so a failing send is not repeated by a second press; the failure is logged."""
	record_sent(lead, zone)
	try:
		send_messages(lead)
	except Exception:
		frappe.log_error(title="Area opened send failed", message=f"Lead {lead}\n{frappe.get_traceback()}")


def send_messages(lead: str) -> None:
	doc = frappe.get_doc(LEAD, lead)
	address = resume_link.get_property(lead)
	slug = offers.STANDARD_SLUG
	page = get_url(f"/offer/{slug}", allow_header_override=False)
	link = f"{page}?resume={resume_link.make_token(lead)}"
	values = {
		"first_name": lead_messages.get_first_name(doc),
		"suburb": (address.address_line2 if address else "") or _("your area"),
		"link": link,
	}
	if doc.email_id:
		send_email(doc, values, page)
	text = _("We now cut lawns in {0}, and your price is ready.").format(values["suburb"])
	message_whatsapp.send_to_lead("Area Opened", lead, values["first_name"], text, link)


def send_email(doc, values: dict, page: str) -> None:
	"""A Communication on the lead. The link is a login-free key to the person's price, so the stored copy and the queued
	mail are redacted once sent, as the portal invite is."""
	template = frappe.get_doc("Email Template", TEMPLATE)
	message = template.get_formatted_response(values)
	communication = send_recorded_email(
		recipients=[doc.email_id],
		subject=template.get_formatted_subject(values),
		message=message,
		reference_doctype=LEAD,
		reference_name=doc.name,
	)
	frappe.db.set_value("Communication", communication, "content", message.replace(values["link"], page))
	frappe.db.set_value("Email Queue", {"communication": communication}, "redact_message_after_send", 1)


def record_sent(lead: str, zone: str) -> None:
	frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": LEAD,
			"reference_name": lead,
			"subject": SENT,
			"content": zone,
		}
	).insert(ignore_permissions=True)


def close_todos(zone: str) -> None:
	for name in frappe.get_all(
		"ToDo",
		filters={"reference_type": "Route Zone", "reference_name": zone, "status": "Open"},
		pluck="name",
		order_by="creation asc",
	):
		frappe.db.set_value("ToDo", name, "status", "Closed")
