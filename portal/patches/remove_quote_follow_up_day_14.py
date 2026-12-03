import frappe

# The follow-ups moved from days 3, 7 and 14 to days 1, 3 and 7 (spec 035 Decision 8); the fixtures hold the three
OLD_NOTIFICATION = "Quote Follow-up Day 14"


def execute():
	if frappe.db.exists("Notification", OLD_NOTIFICATION):
		frappe.delete_doc("Notification", OLD_NOTIFICATION, ignore_permissions=True, force=True)
