import frappe


def delete_records(doctype: str, names: list[str]) -> None:
	"""Deletes records a removed feature left on a dev site; production never had them. Safe to run twice."""
	for name in names:
		if frappe.db.exists(doctype, name):
			frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
