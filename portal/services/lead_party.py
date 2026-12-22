"""Leads as standard ERPNext Leads (spec 062): find or make one by email or phone, add a note, wait on the waitlist,
and link a property. Every offer, referral and contact form request goes through here."""

import frappe
from frappe.utils import now_datetime

from portal.services.message_whatsapp import normalise_phone

LEAD = "Lead"
WAITLIST = "Waitlist"
# A lead nobody has started on. ERPNext moves a lead on from these by itself (a quotation, an opportunity, a customer)
UNSTARTED = ("Lead", "Open")


def get_phone_forms(phone: str | None) -> list[str]:
	"""One number in every form a Lead may store it: 0821230001, 27821230001 and +27821230001."""
	international = normalise_phone(phone)
	if not international:
		return [phone] if phone else []
	forms = [international, f"+{international}"]
	if international.startswith("27"):
		forms.append(f"0{international[2:]}")
	return forms


def find_lead(person: dict) -> str | None:
	"""The same person is matched by phone (in any form) or email, so a request never makes a second lead."""
	phones = get_phone_forms(person["phone"])
	for field, value in (
		("mobile_no", ["in", phones or [""]]),
		("phone", ["in", phones or [""]]),
		("email_id", person["email"] or "-"),
	):
		lead = frappe.db.get_value(LEAD, {field: value}, "name", order_by="creation asc")
		if lead:
			return lead
	return None


def make_lead(person: dict, source: str, campaign: str | None = None) -> str:
	source = campaign or source
	if not frappe.db.exists("Lead Source", source):
		frappe.get_doc({"doctype": "Lead Source", "source_name": source}).insert(ignore_permissions=True)
	first_name, _separator, last_name = person["name"].partition(" ")
	lead = frappe.get_doc(
		{
			"doctype": LEAD,
			"first_name": first_name,
			"last_name": last_name,
			"email_id": person["email"],
			"mobile_no": person["phone"],
			"city": person.get("city") or person.get("suburb"),
			"source": campaign or source,
			"campaign_name": campaign,
		}
	)
	# Not a Lead field: only the naming hook reads it, to give the lead a readable code (spec 022)
	lead.address_line1 = person.get("address")
	lead.insert(ignore_permissions=True)
	return lead.name


def get_or_make_lead(person: dict, source: str, campaign: str | None = None) -> str:
	lead = find_lead(person)
	if not lead:
		return make_lead(person, source, campaign)
	set_campaign(lead, campaign)
	return lead


def add_note(lead: str, title: str, content: str) -> None:
	"""A row of the Lead's notes. A note has no title field, so the title opens the text."""
	doc = frappe.get_doc(LEAD, lead)
	doc.append(
		"notes",
		{
			"note": f"<p><strong>{frappe.utils.escape_html(title)}</strong></p>{content}",
			"added_by": frappe.session.user,
			"added_on": now_datetime(),
		},
	)
	doc.save(ignore_permissions=True)


def set_campaign(lead: str, campaign: str | None) -> None:
	"""The offer the lead asked for most recently, so a staff quote carries its campaign. A person waiting for their
	area keeps the campaign of the first request: later offers only add a note (spec 062)."""
	if not campaign:
		return
	current = frappe.db.get_value(LEAD, lead, ["status", "campaign_name"], as_dict=True)
	if current.status == WAITLIST and current.campaign_name:
		return
	frappe.db.set_value(LEAD, lead, "campaign_name", campaign, update_modified=False)


def leave_waitlist(lead: str) -> None:
	"""A waitlisted lead whose property is now served carries on with the normal sign-up as an open lead."""
	if frappe.db.get_value(LEAD, lead, "status") == WAITLIST:
		doc = frappe.get_doc(LEAD, lead)
		doc.status = "Open"
		doc.save(ignore_permissions=True)


def get_campaign(lead: str) -> str | None:
	return frappe.db.get_value(LEAD, lead, "campaign_name") or None


def set_waitlist_status(lead: str) -> bool:
	"""A new lead, or one nobody has started on, waits. An ongoing conversation is never set back (spec 027 Decision 5).
	True when the lead has just joined the waitlist, so its email is sent once."""
	if frappe.db.get_value(LEAD, lead, "status") not in UNSTARTED:
		return False
	doc = frappe.get_doc(LEAD, lead)
	doc.status = WAITLIST
	doc.save(ignore_permissions=True)
	return True


def is_converted(lead: str) -> bool:
	"""ERPNext marks the Lead Converted when its Customer is made; a Customer with the lead's name says the same."""
	return frappe.db.get_value(LEAD, lead, "status") == "Converted" or bool(
		frappe.db.exists("Customer", {"lead_name": lead})
	)
