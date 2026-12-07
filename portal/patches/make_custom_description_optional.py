import frappe

DOCTYPES = ("Quotation", "Sales Invoice", "Subscription")


def execute():
	"""A hand-made mandatory Description custom field on Quotation, Sales Invoice and Subscription stopped invoices and
	payments the app makes on its own (production, 2026-12-07). The app never fills it, so it is optional. Safe to run twice."""
	for doctype in DOCTYPES:
		name = frappe.db.get_value("Custom Field", {"dt": doctype, "fieldname": "custom_description"})
		if name and frappe.db.get_value("Custom Field", name, "reqd"):
			frappe.db.set_value("Custom Field", name, "reqd", 0)
			frappe.clear_cache(doctype=doctype)
