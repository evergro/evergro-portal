"""Tells staff about a skip or a request to move a visit (spec 042): a ToDo for every user who may accept it, and a
Raven post when Raven is installed."""

import frappe
from frappe.permissions import get_doctype_roles

from portal.services import visit_change_raven

VISIT = "Service Visit"


def get_accepting_users() -> list[str]:
	"""Enabled system users holding a role with write on Service Visit (spec 042 Decision 10)."""
	roles = get_doctype_roles(VISIT, "write")
	if not roles:
		return []
	has_role, user = frappe.qb.DocType("Has Role"), frappe.qb.DocType("User")
	return (
		frappe.qb.from_(has_role)
		.join(user)
		.on(user.name == has_role.parent)
		.select(user.name)
		.distinct()
		.where(has_role.parenttype == "User")
		.where(has_role.role.isin(roles))
		.where(user.enabled == 1)
		.where(user.user_type == "System User")
		.orderby(user.name)
	).run(pluck="name")


def alert_staff(visit, text: str, is_reply: bool = False) -> None:
	users = get_accepting_users()
	for user in users:
		frappe.get_doc(
			{
				"doctype": "ToDo",
				"allocated_to": user,
				"description": text,
				"reference_type": VISIT,
				"reference_name": visit.name,
				"priority": "High" if visit.customer_request == "Reschedule requested" else "Medium",
			}
		).insert(ignore_permissions=True)
	visit_change_raven.post(visit, text, users, is_reply=is_reply)


def close_todos(visit_name: str) -> None:
	"""Closes the open ToDos of a visit once its request is answered. Saved one by one, so Desk's assignment list updates."""
	for name in frappe.get_all(
		"ToDo",
		filters={"reference_type": VISIT, "reference_name": visit_name, "status": "Open"},
		pluck="name",
	):
		todo = frappe.get_doc("ToDo", name)
		todo.status = "Closed"
		todo.save(ignore_permissions=True)
