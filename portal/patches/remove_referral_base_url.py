import frappe


def execute():
	"""The referral link is built from the site URL now, so the stored base URL is dropped."""
	frappe.db.delete("Singles", {"doctype": "Evergro Portal Settings", "field": "referral_base_url"})
