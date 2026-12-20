"""Read a Lead's notes in tests (spec 062): each note is a row of the Lead's `notes` table that opens with its title."""

import frappe


def get_notes(lead: str, title_prefix: str = "") -> list[str]:
	"""The text of the Lead's notes, oldest first, whose title starts with the prefix."""
	opening = f"<p><strong>{title_prefix}"
	rows = frappe.get_all(
		"CRM Note", filters={"parent": lead, "parenttype": "Lead"}, fields=["note"], order_by="idx asc"
	)
	return [row.note for row in rows if row.note.startswith(opening)]


def remove_leads(filters: dict) -> None:
	"""Delete Leads and their notes by query. A raw delete of the Lead alone leaves the notes, and a new lead of the same
	name inherits them. Not `delete_doc`: that also deletes the lead's contacts, which a call log may link."""
	leads = frappe.get_all("Lead", filters=filters, pluck="name")
	frappe.db.delete("CRM Note", {"parenttype": "Lead", "parent": ["in", leads or [""]]})
	# A new lead can get the name of a deleted one (the code names repeat), and would inherit its addresses
	frappe.db.delete("Dynamic Link", {"link_doctype": "Lead", "link_name": ["in", leads or [""]]})
	for doctype, fields in (
		("Comment", ("reference_doctype", "reference_name")),
		("Communication", ("reference_doctype", "reference_name")),
		("Notification Log", ("document_type", "document_name")),
	):
		frappe.db.delete(doctype, {fields[0]: "Lead", fields[1]: ["in", leads or [""]]})
	# ...and would be taken for the earlier Customer made from it, with that Customer's properties
	frappe.db.sql("update `tabCustomer` set lead_name = null where lead_name in %s", (leads or [""],))
	frappe.db.delete("Lead", {"name": ["in", leads or [""]]})
