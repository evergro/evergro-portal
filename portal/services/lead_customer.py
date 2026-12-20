"""The Customer of a Lead's property (spec 028 Decision 5, spec 062). A Subscription takes a Customer, so a lead's
property gets one by ERPNext's own conversion before it is subscribed. Spec 029 makes the customer at sign-up with the
same service."""

import frappe
from erpnext.selling.doctype.quotation.quotation import create_customer_from_lead
from frappe import _
from frappe.contacts.doctype.address.address import get_preferred_address
from frappe.utils.nestedset import get_root_of

from portal.services.properties import SERVICE

LEAD = "Lead"
RESIDENTIAL = "Residential"


def get_link(address, doctype: str) -> str | None:
	return next((link.link_name for link in address.links if link.link_doctype == doctype), None)


def make_customer_from_lead(address, ignore_permissions: bool = False) -> str:
	"""The Address's Customer. A lead's property gets one, made once by ERPNext's own conversion: a second call, or
	another property of the same lead, finds it. ERPNext links the lead's Address and Contact to the Customer and marks
	the lead Converted; this adds the Service address type and the Customer's primary contact."""
	customer = get_link(address, "Customer")
	if customer:
		return customer
	lead = get_link(address, LEAD)
	if not lead:
		frappe.throw(_("Address {0} is linked to no customer and no Lead.").format(address.name))
	customer = find_lead_customer(lead) or make_customer(lead, ignore_permissions)
	# ERPNext saved the Address while it linked the customer, so this copy is old
	address.reload()
	if not get_link(address, "Customer"):
		address.append("links", {"link_doctype": "Customer", "link_name": customer})
	make_service_address(address)
	address.save(ignore_permissions=ignore_permissions)
	link_contact(get_contact(frappe.get_doc(LEAD, lead)), customer)
	return customer


def make_service_address(address) -> None:
	"""The lead's garden becomes the customer's Service address, and its preferred billing address when none is, so a
	new customer has one address and no Billing copy (owner, 2026-12-03, spec 041). A Billing address stays Billing."""
	if address.address_type == "Other":
		address.address_type = SERVICE
	if address.address_type == SERVICE and not any(
		get_preferred_address(link.link_doctype, link.link_name) for link in address.links
	):
		address.is_primary_address = 1


def find_lead_customer(lead: str) -> str | None:
	"""The Customer ERPNext made from the lead, for another property of the same lead."""
	return frappe.db.get_value("Customer", {"lead_name": lead}, "name")


def make_customer(lead: str, ignore_permissions: bool = False) -> str:
	"""ERPNext's own Lead to Customer, as a quote to the lead does it. The name comes from spec 022's code and the
	customer group from Selling Settings (Residential)."""
	return create_customer_from_lead(lead, ignore_permissions=ignore_permissions).name


def get_residential_group() -> str:
	if not frappe.db.exists("Customer Group", RESIDENTIAL):
		frappe.get_doc(
			{
				"doctype": "Customer Group",
				"customer_group_name": RESIDENTIAL,
				"parent_customer_group": get_root_of("Customer Group"),
			}
		).insert(ignore_permissions=True)
	return RESIDENTIAL


def get_contact(lead) -> str:
	"""The lead's Contact: linked to it, else one with the same email or phone, else a new one."""
	linked = frappe.db.get_value(
		"Dynamic Link", {"parenttype": "Contact", "link_doctype": LEAD, "link_name": lead.name}, "parent"
	)
	found = (
		linked
		or (lead.email_id and frappe.db.get_value("Contact Email", {"email_id": lead.email_id}, "parent"))
		or (lead.mobile_no and frappe.db.get_value("Contact Phone", {"phone": lead.mobile_no}, "parent"))
	)
	return found or make_contact(lead)


def make_contact(lead) -> str:
	contact = frappe.get_doc(
		{"doctype": "Contact", "first_name": lead.first_name or lead.lead_name, "last_name": lead.last_name}
	)
	if lead.email_id:
		contact.append("email_ids", {"email_id": lead.email_id, "is_primary": 1})
	if lead.mobile_no:
		contact.append("phone_nos", {"phone": lead.mobile_no, "is_primary_mobile_no": 1})
	contact.insert(ignore_permissions=True)
	return contact.name


def link_contact(contact: str, customer: str) -> None:
	doc = frappe.get_doc("Contact", contact)
	if not any(link.link_doctype == "Customer" and link.link_name == customer for link in doc.links):
		doc.append("links", {"link_doctype": "Customer", "link_name": customer})
		doc.save(ignore_permissions=True)
	if not frappe.db.get_value("Customer", customer, "customer_primary_contact"):
		frappe.db.set_value("Customer", customer, "customer_primary_contact", contact)
