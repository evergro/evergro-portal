"""The optional "also tell this person about visits" contact on a plan (spec 061 Decision 20).

One name and one phone on the Subscription, for WhatsApp visit messages only. The customer must confirm that the person
agreed; without that nothing is sent. It is not a payer or occupant split, and it never carries marketing."""

import frappe
from frappe import _

from portal.services import plan_access, whatsapp

NAME, PHONE, AGREED = "custom_also_notify_name", "custom_also_notify_phone", "custom_also_notify_agreed"
# The visit messages the contact gets. Money, account and security messages stay with the customer
VISIT_KINDS = (
	"Visit Tomorrow",
	"Visit Done",
	"Visit Moved",
	"Visit Skipped",
	"Visit Rain Delay",
	"Visit Day Changed",
)


class ContactNotValid(frappe.ValidationError):
	pass


def get_state(subscription) -> dict | None:
	"""What the plan page shows, or None when no one is set."""
	if not subscription.get(NAME):
		return None
	return {
		"name": subscription.get(NAME),
		"phone": subscription.get(PHONE),
		"isAgreed": bool(subscription.get(AGREED)),
	}


def save(subscription_name: str, customer: str, name: str, phone: str, is_agreed: bool) -> dict | None:
	"""Sets the contact; an empty name and phone removes it. The phone must be a number we can send to."""
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	name, phone = (name or "").strip(), (phone or "").strip()
	if not name and not phone:
		values = {NAME: None, PHONE: None, AGREED: 0}
	else:
		values = get_checked_values(name, phone, is_agreed)
	subscription.update(values)
	subscription.save(ignore_permissions=True)
	return get_state(subscription)


def get_checked_values(name: str, phone: str, is_agreed: bool) -> dict:
	if not name or not whatsapp.normalise_phone(phone):
		frappe.throw(_("Enter their name and a mobile number."), ContactNotValid)
	if not is_agreed:
		frappe.throw(_("Please confirm that they agreed to get these messages."), ContactNotValid)
	return {NAME: name[:140], PHONE: phone, AGREED: 1}


def get_contact_phone(subscription_name: str) -> str | None:
	"""The sendable phone of an agreed contact, else None."""
	name, phone, is_agreed = frappe.db.get_value("Subscription", subscription_name, [NAME, PHONE, AGREED])
	return whatsapp.normalise_phone(phone) if name and is_agreed else None


def get_visit_subscription(document: tuple[str, str]) -> str | None:
	"""The plan a visit notification is about; any other record has none."""
	if document[0] != "Service Visit":
		return None
	return frappe.db.get_value("Service Visit", document[1], "subscription")
