import frappe


def get_support() -> dict:
	company = frappe.db.get_single_value("Global Defaults", "default_company")
	phone, whatsapp = frappe.db.get_value("Company", company, ["phone_no", "custom_whatsapp"])
	return {"phone": phone or "", "whatsapp": whatsapp or ""}
