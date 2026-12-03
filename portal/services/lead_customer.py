"""The Customer of a CRM Lead's property (spec 028 Decision 5). ERPNext's Quotation and Subscription take a Customer, not
a CRM Lead, so a lead's verified property gets a Customer before it is quoted. Spec 029 makes the customer at sign-up
with the same service."""

import frappe
from frappe import _
from frappe.contacts.doctype.address.address import get_preferred_address
from frappe.utils.nestedset import get_root_of

from portal.services import naming
from portal.services.properties import SERVICE

LEAD = "CRM Lead"
RESIDENTIAL = "Residential"


def get_link(address, doctype: str) -> str | None:
	return next((link.link_name for link in address.links if link.link_doctype == doctype), None)


def make_customer_from_lead(address, ignore_permissions: bool = False) -> str:
	"""The Address's Customer. A lead's property gets one, made once: a second call, or another property of the same
	lead, finds it. The Address and the Contact are linked to it and the lead is marked converted."""
	customer = get_link(address, "Customer")
	if customer:
		return customer
	lead = get_link(address, LEAD)
	if not lead:
		frappe.throw(_("Address {0} is linked to no customer and no CRM Lead.").format(address.name))
	lead_doc = frappe.get_doc(LEAD, lead)
	customer = find_lead_customer(lead) or make_customer(lead_doc, address, ignore_permissions)
	address.append("links", {"link_doctype": "Customer", "link_name": customer})
	make_service_address(address)
	address.save(ignore_permissions=ignore_permissions)
	link_contact(get_contact(lead_doc), customer)
	frappe.db.set_value(LEAD, lead, "converted", 1)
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
	"""A Customer already made for another property of the same lead."""
	addresses = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "link_doctype": LEAD, "link_name": lead},
		pluck="parent",
	)
	customers = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "parent": ["in", addresses or [""]], "link_doctype": "Customer"},
		pluck="link_name",
		limit=1,
	)
	return customers[0] if customers else None


def make_customer(lead, address, ignore_permissions: bool = False) -> str:
	"""Named by spec 022 from the person and the property. The customer group is Residential, made when missing."""
	is_company = not lead.first_name and bool(lead.organization)
	name = lead.organization if is_company else " ".join(filter(None, (lead.first_name, lead.last_name)))
	customer = frappe.get_doc(
		{
			"doctype": "Customer",
			"customer_name": name or lead.lead_name,
			"customer_type": "Company" if is_company else "Individual",
			"customer_group": get_residential_group(),
		}
	)
	code = naming.get_code(customer.customer_name, is_company, address.address_line1, address.city)
	customer.insert(
		set_name=naming.get_free_name("Customer", "", code), ignore_permissions=ignore_permissions
	)
	return customer.name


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
		or (lead.email and frappe.db.get_value("Contact Email", {"email_id": lead.email}, "parent"))
		or (lead.mobile_no and frappe.db.get_value("Contact Phone", {"phone": lead.mobile_no}, "parent"))
	)
	return found or make_contact(lead)


def make_contact(lead) -> str:
	contact = frappe.get_doc(
		{"doctype": "Contact", "first_name": lead.first_name or lead.lead_name, "last_name": lead.last_name}
	)
	if lead.email:
		contact.append("email_ids", {"email_id": lead.email, "is_primary": 1})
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
