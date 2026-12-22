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


def is_staff_user(user: str | None) -> bool:
	"""An enabled staff login. A customer, Administrator, Guest and a disabled user are not a person who can sign."""
	if not get_active_user(user):
		return False
	return frappe.db.get_value("User", user, "user_type") == "System User"


def get_first_name(user: str) -> str | None:
	return ((frappe.db.get_value("User", user, "first_name") or "").split() or [None])[0]


def get_quote_sender_user(quotation) -> str | None:
	"""The staff user a follow-up comes from: who made the quote, else the Quote follow-up agent of the settings."""
	for user in (quotation.get("owner"), frappe.db.get_single_value(SETTINGS, "quote_follow_up_agent")):
		if is_staff_user(user) and get_first_name(user):
			return user
	return None


def get_quote_sender(quotation) -> dict:
	"""Who a follow-up is signed by (spec 066 Decision 4): the person who made the quote, else the Quote follow-up agent
	of the settings, else the team. `isPerson` tells the text to say "I" or "we"."""
	user = get_quote_sender_user(quotation)
	if user:
		return {"name": get_first_name(user), "isPerson": True}
	return {"name": _("the Evergro team"), "isPerson": False}
