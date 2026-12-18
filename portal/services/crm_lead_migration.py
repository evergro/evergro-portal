"""Copy Frappe CRM leads to standard ERPNext Leads (spec 062 Phase 5).

Safe to run twice: a Lead lists the CRM Leads it came from in `custom_crm_lead`, and a CRM Lead already listed is only
re-linked. Nothing in CRM is changed or deleted. Two CRM Leads with one email become one Lead, because ERPNext allows
one Lead for an email."""

from collections import Counter

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_field
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.utils import cint

from portal.services import lead_party, resume_link

CRM = "CRM Lead"
# CRM's own statuses. Anything else a site added is an open conversation
STATUS_MAP = {
	"New": "Lead",
	"Contacted": "Open",
	"Nurture": "Interested",
	"Qualified": "Interested",
	"Waitlist": lead_party.WAITLIST,
	"Converted": "Converted",
	"Unqualified": "Do Not Contact",
	"Junk": "Do Not Contact",
}
CONVERTED = "Converted"
COPIED_COMMENT_TYPES = ("Comment", "Info")


def get_status(crm) -> str:
	return CONVERTED if cint(crm.converted) else STATUS_MAP.get(crm.status, "Open")


def make_schema() -> None:
	"""The marker field and the Waitlist status, which the fixtures also hold. Fixtures sync after the patches, so a
	migrate would copy the leads before they existed."""
	create_custom_field(
		"Lead",
		{
			"fieldname": "custom_crm_lead",
			"label": "Copied from CRM Lead",
			"fieldtype": "Small Text",
			"read_only": 1,
			"insert_after": "lead_owner",
			"description": "The CRM Lead or Leads this Lead was copied from, one name a line (spec 062). The migration patch reads it so it runs twice safely.",
		},
	)
	options = frappe.get_meta("Lead").get_field("status").options.split("\n")
	if lead_party.WAITLIST not in options:
		make_property_setter("Lead", "status", "options", "\n".join([*options, lead_party.WAITLIST]), "Text")


def migrate() -> Counter:
	"""Every CRM Lead gets a Lead. Counts of what was done are returned and printed by the patch."""
	counts = Counter()
	if not frappe.db.exists("DocType", CRM):
		return counts
	make_schema()
	is_contact_creation_on = frappe.db.get_single_value("CRM Settings", "auto_creation_of_contact")
	# The lead's Contact, if it has one, is linked below; a second one would duplicate it
	frappe.db.set_single_value("CRM Settings", "auto_creation_of_contact", 0)
	try:
		for crm in frappe.get_all(CRM, fields=["*"], order_by="creation asc, name asc"):
			migrate_lead(crm, counts)
	finally:
		frappe.db.set_single_value("CRM Settings", "auto_creation_of_contact", is_contact_creation_on)
	counts["crm_leads"] = frappe.db.count(CRM)
	counts["leads"] = frappe.db.count("Lead")
	return counts


def migrate_lead(crm, counts: Counter) -> None:
	lead = find_copy(crm.name)
	if lead:
		counts["already_copied"] += 1
	else:
		lead, is_merged = copy_lead(crm)
		copy_notes(crm.name, lead)
		counts["notes"] += copy_history(crm.name, lead)
		counts["merged" if is_merged else "copied"] += 1
	counts["links"] += link_party_records(crm.name, lead)
	counts["customers_linked"] += link_customer(crm, lead)
	counts["referrals"] += link_referrals(crm.name, lead)


def find_copy(crm_name: str) -> str | None:
	"""The Lead whose `custom_crm_lead` lists the CRM Lead, matched by whole line, not by part of a name."""
	for lead, listed in frappe.get_all(
		"Lead",
		filters=[["custom_crm_lead", "like", f"%{crm_name}%"]],
		fields=["name", "custom_crm_lead"],
		as_list=True,
		order_by="creation asc",
	):
		if crm_name in (listed or "").split("\n"):
			return lead
	return None


def add_marker(lead: str, crm_name: str) -> None:
	listed = frappe.db.get_value("Lead", lead, "custom_crm_lead") or ""
	frappe.db.set_value("Lead", lead, "custom_crm_lead", "\n".join(filter(None, [listed, crm_name])))


def copy_lead(crm) -> tuple[str, bool]:
	"""The new Lead, or the Lead that already has the CRM Lead's email."""
	existing = crm.email and frappe.db.get_value("Lead", {"email_id": crm.email}, "name")
	if existing:
		add_marker(existing, crm.name)
		return existing, True
	if crm.source and not frappe.db.exists("Lead Source", crm.source):
		frappe.get_doc({"doctype": "Lead Source", "source_name": crm.source}).insert(ignore_permissions=True)
	lead = frappe.get_doc(
		{
			"doctype": "Lead",
			"salutation": crm.salutation,
			"first_name": crm.first_name,
			"middle_name": crm.middle_name,
			"last_name": crm.last_name,
			"lead_name": crm.lead_name,
			"company_name": crm.organization,
			"job_title": crm.job_title,
			"email_id": crm.email,
			"mobile_no": crm.mobile_no,
			"phone": crm.phone,
			"website": crm.website,
			"source": crm.source,
			"lead_owner": crm.lead_owner if crm.lead_owner != crm.email else None,
			"status": get_status(crm),
			"city": get_city(crm.name),
			"custom_crm_lead": crm.name,
		}
	)
	lead.flags.ignore_email_validation = True
	lead.insert(ignore_permissions=True, set_name=get_name(crm.name))
	# The lead keeps the date the person first asked
	frappe.db.set_value("Lead", lead.name, "creation", crm.creation, update_modified=False)
	return lead.name, False


def get_name(crm_name: str) -> str | None:
	"""A CRM code name (spec 022) keeps its code. A series name would clash with ERPNext's own series, so it is renamed."""
	name = "LD-" + crm_name.removeprefix("CRM-LD-")
	return name if crm_name.startswith("CRM-LD-") and not frappe.db.exists("Lead", name) else None


def get_city(crm_name: str) -> str | None:
	address = frappe.db.get_value(
		"Dynamic Link", {"parenttype": "Address", "link_doctype": CRM, "link_name": crm_name}, "parent"
	)
	return address and frappe.db.get_value("Address", address, "city")


def copy_notes(crm_name: str, lead: str) -> None:
	"""Each FCRM Note becomes a row of the Lead's notes, dated as the original."""
	notes = frappe.get_all(
		"FCRM Note",
		filters={"reference_doctype": CRM, "reference_docname": crm_name},
		fields=["title", "content", "creation", "owner"],
		order_by="creation asc",
	)
	if not notes:
		return
	doc = frappe.get_doc("Lead", lead)
	for note in notes:
		doc.append(
			"notes",
			{
				"note": f"<p><strong>{frappe.utils.escape_html(note.title or '')}</strong></p>{note.content or ''}",
				"added_by": note.owner,
				"added_on": note.creation,
			},
		)
	doc.flags.ignore_email_validation = True
	doc.save(ignore_permissions=True)


def copy_history(crm_name: str, lead: str) -> int:
	"""Comments and Communications are copied without running hooks, so no email goes out. A resume link is not copied:
	the person gets a new one."""
	copied = 0
	for doctype, extra in (
		("Comment", {"comment_type": ["in", COPIED_COMMENT_TYPES]}),
		("Communication", {}),
	):
		for name in frappe.get_all(
			doctype,
			filters={"reference_doctype": CRM, "reference_name": crm_name, **extra},
			pluck="name",
			order_by="creation asc",
		):
			doc = frappe.get_doc(doctype, name)
			if doctype == "Comment" and doc.subject == resume_link.SUBJECT:
				continue
			copy_without_hooks(doc, lead)
			copied += 1
	return copied


def copy_without_hooks(doc, lead: str) -> None:
	copy = frappe.copy_doc(doc)
	copy.name = frappe.generate_hash(length=10)
	copy.reference_doctype = lead_party.LEAD
	copy.reference_name = lead
	copy.docstatus = 0
	copy.creation, copy.modified, copy.owner = doc.creation, doc.modified, doc.owner
	copy.db_insert()
	for row in copy.get_all_children():
		row.name, row.parent, row.parenttype, row.docstatus = (
			frappe.generate_hash(length=10),
			copy.name,
			copy.doctype,
			0,
		)
		row.db_insert()


def link_party_records(crm_name: str, lead: str) -> int:
	"""The Address and Contact links of the CRM Lead gain a link to the Lead; the old link stays."""
	added = 0
	rows = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": ["in", ["Address", "Contact"]], "link_doctype": CRM, "link_name": crm_name},
		fields=["parent", "parenttype"],
	)
	for row in rows:
		filters = {
			"parent": row.parent,
			"parenttype": row.parenttype,
			"link_doctype": "Lead",
			"link_name": lead,
		}
		if frappe.db.exists("Dynamic Link", filters):
			continue
		position = len(frappe.get_all("Dynamic Link", {"parent": row.parent, "parenttype": row.parenttype}))
		frappe.get_doc(
			{**filters, "doctype": "Dynamic Link", "parentfield": "links", "idx": position + 1}
		).db_insert()
		added += 1
	return added


def get_customer(crm_name: str) -> str | None:
	"""The Customer on an Address of the CRM Lead, as the old sign-up made it."""
	addresses = frappe.get_all(
		"Dynamic Link", {"parenttype": "Address", "link_doctype": CRM, "link_name": crm_name}, pluck="parent"
	)
	return frappe.db.get_value(
		"Dynamic Link",
		{"parenttype": "Address", "parent": ["in", addresses or [""]], "link_doctype": "Customer"},
		"link_name",
	)


def link_customer(crm, lead: str) -> int:
	"""A converted lead links to its Customer, as ERPNext does (`lead_name`), and the Lead says Converted."""
	customer = get_customer(crm.name)
	if not customer and not cint(crm.converted):
		return 0
	frappe.db.set_value("Lead", lead, "status", CONVERTED, update_modified=False)
	is_free = not frappe.db.exists("Customer", {"lead_name": lead})
	if customer and is_free and not frappe.db.get_value("Customer", customer, "lead_name"):
		frappe.db.set_value("Customer", customer, "lead_name", lead, update_modified=False)
		return 1
	return 0


def link_referrals(crm_name: str, lead: str) -> int:
	rows = frappe.get_all(
		"Customer Referral", {"crm_lead": crm_name, "lead": ["is", "not set"]}, pluck="name"
	)
	for name in rows:
		frappe.db.set_value("Customer Referral", name, "lead", lead, update_modified=False)
	return len(rows)
