"""Messages to a person who is not a customer yet: the enquiry received and the waitlist joined (spec 061).

The email is a Notification whose Method event is called here, so staff edit the words in the Notification list. The
The waitlist WhatsApp is a Notification Log of its own (`message_whatsapp`). Every lead that reaches these calls ticked the consent box on the form. A send
that fails is logged and never undoes the request the person made."""

import frappe
from frappe import _

from portal.services import message_blocks, message_whatsapp, waitlist

ENQUIRY_METHOD = "portal_enquiry_received"
WAITLIST_METHOD = "portal_waitlist_joined"


def get_first_name(lead) -> str:
	return lead.first_name or "there"


def send_without_blocking(action, lead: str) -> None:
	try:
		action(lead)
	except Exception:
		frappe.log_error(
			title=f"Lead message failed: {action.__name__}", message=f"Lead {lead}\n{frappe.get_traceback()}"
		)


def send_enquiry_received(lead: str) -> None:
	"""A contact form message or a quote request that the office will answer: one thank-you, no promise of a reply."""
	send_without_blocking(send_enquiry, lead)


def send_enquiry(lead: str) -> None:
	doc = frappe.get_doc("CRM Lead", lead)
	if doc.email:
		doc.run_method(ENQUIRY_METHOD)


def send_waitlist_joined(lead: str) -> None:
	"""The lead has just joined the waitlist and its property is saved, so the neighbour count includes it."""
	send_without_blocking(send_waitlist, lead)


def send_waitlist(lead: str) -> None:
	doc = frappe.get_doc("CRM Lead", lead)
	if doc.email:
		doc.run_method(WAITLIST_METHOD)
	progress = waitlist.get_neighbour_progress(lead)
	link = message_blocks.get_referral_offer_link()
	text = _(
		"You are on our waiting list for {0}. {1} of {2} neighbours have joined. Tell a neighbour: we visit when {2} are on the list."
	).format(progress["suburb"] or _("your area"), progress["count"], progress["needed"])
	message_whatsapp.send_to_lead("Waitlist Joined", lead, get_first_name(doc), text, link)
