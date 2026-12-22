"""Delete the Document Share Keys of quotes that no longer exist (spec 035). Safe to run twice."""

import frappe


def get_orphans() -> list[str]:
	quotation = frappe.qb.DocType("Quotation")
	key = frappe.qb.DocType("Document Share Key")
	return (
		frappe.qb.from_(key)
		.left_join(quotation)
		.on(quotation.name == key.reference_docname)
		.select(key.name)
		.where((key.reference_doctype == "Quotation") & quotation.name.isnull())
		.run(pluck=True)
	)


def execute():
	orphans = get_orphans()
	if orphans:
		frappe.db.delete("Document Share Key", {"name": ["in", orphans]})
