"""The visitor's property as a standard Address linked to their CRM Lead, and the Waitlist status (spec 027)."""

import json

import frappe
from frappe.contacts.doctype.address.address import get_preferred_address
from frappe.utils import flt

from portal.services.properties import SERVICE

LEAD = "CRM Lead"
WAITLIST = "Waitlist"
COUNTRY = "South Africa"


def make_waitlist_status() -> None:
	"""The CRM Lead Status for people outside every zone. Only with CRM installed, and only once."""
	if not frappe.db.exists("DocType", "CRM Lead Status") or frappe.db.exists("CRM Lead Status", WAITLIST):
		return
	position = frappe.db.sql("select ifnull(max(position), 0) from `tabCRM Lead Status`")[0][0]
	frappe.get_doc(
		{
			"doctype": "CRM Lead Status",
			"lead_status": WAITLIST,
			"type": "On Hold",
			"color": "amber",
			"position": int(position) + 1,
		}
	).insert(ignore_permissions=True)


def set_waitlist_status(lead: str) -> bool:
	"""A new lead, or one nobody has started on (a status of type Open), waits. An ongoing conversation is never set
	back (spec 027 Decision 5). True when the lead has just joined the waitlist, so its email is sent once."""
	status = frappe.db.get_value(LEAD, lead, "status")
	if status != WAITLIST and frappe.db.get_value("CRM Lead Status", status, "type") in (None, "Open"):
		doc = frappe.get_doc(LEAD, lead)
		doc.status = WAITLIST
		doc.save(ignore_permissions=True)
		return True
	return False


def save_property(lead: str, friend: dict, selection: dict) -> str:
	"""The same lead and the same street and postal code update that Address; another place adds one. A verified
	drawing is never changed by a guest."""
	name = find_property(lead, friend["address"], friend.get("postal_code"))
	address = frappe.get_doc("Address", name) if name else make_property(lead, friend)
	if not address.get("custom_lawn_verified"):
		pin = selection.get("pin") or {}
		address.custom_latitude = flt(pin.get("lat"))
		address.custom_longitude = flt(pin.get("lng"))
		shapes = selection.get("shapes") or []
		address.custom_lawn_shapes = shapes if isinstance(shapes, str) else json.dumps(shapes)
	address.save(ignore_permissions=True)
	return address.name


def find_property(lead: str, line: str, postal_code: str | None) -> str | None:
	addresses = frappe.get_all(
		"Address",
		filters=[["Dynamic Link", "link_doctype", "=", LEAD], ["Dynamic Link", "link_name", "=", lead]],
		fields=["name", "address_line1", "pincode"],
	)
	return next(
		(
			address.name
			for address in addresses
			if (address.address_line1 or "").strip().lower() == line.strip().lower()
			and (address.pincode or "") == (postal_code or "")
		),
		None,
	)


def make_property(lead: str, friend: dict):
	return frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": friend["address"],
			# One address per new customer (owner, 2026-12-03): the garden, which is also where invoices go
			"address_type": SERVICE,
			"is_primary_address": 0 if get_preferred_address(LEAD, lead) else 1,
			"address_line1": friend["address"],
			"address_line2": friend["suburb"],
			"city": friend.get("city") or friend["suburb"],
			"pincode": friend.get("postal_code") or "",
			"country": COUNTRY,
			"links": [{"link_doctype": LEAD, "link_name": lead}],
		}
	)
