import frappe
from frappe import _

SETTINGS = "Evergro Portal Settings"
NOTIFICATION_PREFIX = "Quote Follow-up Day"
FOLLOW_UP_PREFIX = "Phone "


def assign_follow_ups() -> None:
	"""Give the agent a ToDo to phone each customer whose quote is due a follow-up today.

	The days and the Open condition belong to the Notifications, so both stay in one place."""
	due = get_due_follow_ups()
	if not due:
		return
	for quotation, day in due:
		agent = get_agent(quotation)
		if not agent:
			frappe.log_error(
				"Quote follow-up has no agent",
				_(
					"Quotation {0} has no assignee or agent. Set Quote follow-up agent in Evergro Portal Settings."
				).format(quotation.name),
			)
			continue
		add_todo(quotation, day, agent)


def get_agent(quotation) -> str | None:
	"""Who phones: the person the Quotation is assigned to, else the agent who made it (its owner), else the setting.
	The setting is only for a quote nobody made, such as one from the portal (spec 020)."""
	return (
		get_assignee(quotation.name)
		or get_active_user(quotation.get("owner"))
		or get_active_user(frappe.db.get_single_value(SETTINGS, "quote_follow_up_agent"))
	)


def get_assignee(quotation: str) -> str | None:
	"""An open assignment made by a person. Our own follow-up ToDos are left out, or they would assign it to itself."""
	for todo in frappe.get_all(
		"ToDo",
		filters={
			"reference_type": "Quotation",
			"reference_name": quotation,
			"status": "Open",
			"description": ("not like", f"{FOLLOW_UP_PREFIX}%"),
		},
		fields=["allocated_to"],
		order_by="creation desc",
	):
		if get_active_user(todo.allocated_to):
			return todo.allocated_to
	return None


def get_active_user(user: str | None) -> str | None:
	"""An enabled user. Administrator and Guest are not an agent: a portal quote is made by Administrator."""
	if not user or user in ("Administrator", "Guest"):
		return None
	return user if frappe.db.get_value("User", user, "enabled") else None


def get_switched_on() -> list[str]:
	return frappe.get_all(
		"Notification", filters={"enabled": 1, "name": ("like", f"{NOTIFICATION_PREFIX}%")}, pluck="name"
	)


def remember_switches() -> None:
	"""before_migrate. A migrate imports the fixture over the site's Notifications every time (Frappe passes force), so
	the follow-ups staff switched on are noted here and switched on again after it (spec 045 Decision 1)."""
	frappe.flags.quote_follow_ups_on = get_switched_on()


def restore_switches() -> None:
	"""after_migrate. The app owns the wording, the days and the condition; the site owns the on/off switch."""
	for name in frappe.flags.pop("quote_follow_ups_on", None) or []:
		if frappe.db.exists("Notification", name):
			frappe.db.set_value("Notification", name, "enabled", 1)


def get_due_follow_ups() -> list[tuple]:
	due = []
	for name in get_switched_on():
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
