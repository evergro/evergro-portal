import frappe
from frappe import _

SETTINGS = "Evergro Portal Settings"
NOTIFICATION_PREFIX = "Quote Follow-up Day"


def assign_follow_ups() -> None:
	"""Give the agent a ToDo to phone each customer whose quote is due a follow-up today.

	The days and the Open condition belong to the Notifications, so both stay in one place."""
	due = get_due_follow_ups()
	if not due:
		return
	agent = frappe.db.get_single_value(SETTINGS, "quote_follow_up_agent")
	if not agent:
		frappe.log_error(
			"Quote follow-up has no agent",
			_("Set Quote follow-up agent in Evergro Portal Settings. Quotations are due a phone call."),
		)
		return
	for quotation, day in due:
		add_todo(quotation, day, agent)


def get_due_follow_ups() -> list[tuple]:
	due = []
	for name in frappe.get_all(
		"Notification", filters={"enabled": 1, "name": ("like", f"{NOTIFICATION_PREFIX}%")}, pluck="name"
	):
		notification = frappe.get_doc("Notification", name)
		for quotation in notification.get_documents_for_today():
			due.append((quotation, notification.days_in_advance))
	return due


def add_todo(quotation, day: int, agent: str) -> None:
	description = get_todo_description(quotation, day)
	if frappe.db.exists(
		"ToDo", {"reference_type": "Quotation", "reference_name": quotation.name, "description": description}
	):
		return
	frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": agent,
			"reference_type": "Quotation",
			"reference_name": quotation.name,
			"description": description,
			"assigned_by": "Administrator",
		}
	).insert(ignore_permissions=True)


def get_todo_description(quotation, day: int) -> str:
	return _("Phone {0} about quote {1}, sent {2} days ago.").format(
		quotation.customer_name or quotation.party_name, quotation.name, day
	)
