import frappe

from portal.patches.remove_records import delete_records, delete_settings


def execute():
	"""The Service Closure table and its messages are gone: a break is a Holiday List now (spec 061, 2026-12-18)."""
	delete_records("Notification", ["Winter Rest Heads-up", "Winter Rest Welcome Back"])
	delete_records("Notification Type", ["Winter Rest Heads-up", "Winter Rest Welcome Back"])
	delete_settings(["closure_heads_up_days"])
	delete_records("DocType", ["Service Closure"])
	frappe.db.sql_ddl("drop table if exists `tabService Closure`")
