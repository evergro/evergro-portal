"""The link in the Area Opened message: `/offer/<campaign>?resume=<token>` (spec 061, Phase 4).

One purpose: it opens the offer flow at the price with the lead's own name, phone, email, pin and drawn shapes filled in.
It gives no login and no other data. Only a hash of the token is stored, as the content of a Comment on the lead whose
age is the link's age, so a leaked database cannot be used to open anyone's price. It stops working when it is older
than the setting, or when the lead has signed up (a Customer exists for it)."""

import hashlib
import json
import secrets

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, now_datetime

from portal.services import lead_customer

LEAD = "CRM Lead"
SETTINGS = "Evergro Portal Settings"
SUBJECT = "Offer resume link"
# One answer for every reason, so the page never tells whether a link ever existed
EXPIRED = (
	"This link has expired or was already used. Start again and we will work out your price in a minute."
)


class InvalidResumeLink(frappe.ValidationError):
	pass


def get_hash(token: str) -> str:
	return hashlib.sha256(token.encode()).hexdigest()


def make_token(lead: str) -> str:
	"""A new link for the lead; an older one stops working, so a person has one live link."""
	frappe.db.delete(
		"Comment",
		{"reference_doctype": LEAD, "reference_name": lead, "comment_type": "Info", "subject": SUBJECT},
	)
	token = secrets.token_urlsafe(32)
	frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": LEAD,
			"reference_name": lead,
			"subject": SUBJECT,
			"content": get_hash(token),
		}
	).insert(ignore_permissions=True)
	return token


def get_lead(token) -> str:
	"""The lead behind a live token, else one error for a wrong, tampered, expired or used link."""
	if not isinstance(token, str) or not 20 <= len(token) <= 100:
		frappe.throw(_(EXPIRED), InvalidResumeLink)
	row = frappe.db.get_value(
		"Comment",
		{"comment_type": "Info", "subject": SUBJECT, "content": get_hash(token), "reference_doctype": LEAD},
		["reference_name", "creation"],
		as_dict=True,
	)
	if not row or is_expired(row.creation) or is_signed_up(row.reference_name):
		frappe.throw(_(EXPIRED), InvalidResumeLink)
	return row.reference_name


def is_expired(created) -> bool:
	days = cint(frappe.db.get_single_value(SETTINGS, "resume_link_days"))
	return now_datetime() > add_days(created, days)


def is_signed_up(lead: str) -> bool:
	return bool(frappe.db.get_value(LEAD, lead, "converted") or lead_customer.find_lead_customer(lead))


def get_prefill(token) -> dict:
	"""What the offer flow needs to open at the price: the person and the first property of the lead."""
	lead = frappe.get_doc(LEAD, get_lead(token))
	address = get_property(lead.name)
	if not address:
		frappe.throw(_(EXPIRED), InvalidResumeLink)
	return {
		"name": " ".join(filter(None, (lead.first_name, lead.last_name))),
		"email": lead.email or "",
		"phone": lead.mobile_no or "",
		"street": address.address_line1,
		"suburb": address.address_line2 or "",
		"city": address.city or "",
		"postalCode": address.pincode or "",
		"pin": {"lat": flt(address.custom_latitude), "lng": flt(address.custom_longitude)},
		"shapes": json.loads(address.custom_lawn_shapes or "[]"),
	}


def get_property(lead: str):
	names = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "link_doctype": LEAD, "link_name": lead},
		pluck="parent",
		order_by="creation asc",
	)
	return frappe.get_doc("Address", names[0]) if names else None
