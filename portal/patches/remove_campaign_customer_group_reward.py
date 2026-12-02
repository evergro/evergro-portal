import frappe
from frappe.utils.fixtures import sync_fixtures


def execute():
	"""The Customer group reward type is gone (spec 025). A Campaign that still has it keeps no reward. Safe to run twice."""
	frappe.db.set_value("Campaign", {"custom_reward_type": "Customer group"}, "custom_reward_type", "")
	if frappe.db.exists("Custom Field", "Campaign-custom_reward_customer_group"):
		frappe.delete_doc("Custom Field", "Campaign-custom_reward_customer_group", force=True)
	sync_fixtures("portal")
