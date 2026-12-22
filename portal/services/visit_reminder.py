"""The 17:30 reminder (spec 072): one open ToDo per Dispatcher that lists the visits still open. The same ToDo is
brought up to date each day and closed when nothing is open. No email is sent."""

import frappe
from frappe import _
from frappe.utils import escape_html, get_url_to_form, get_url_to_report, nowdate

from portal.services import visit_change_alerts, visit_closing
from portal.services.dispatcher import ROLE
from portal.services.serializers import get_visit_date_text

# The ToDo is found again by the report it points at
REFERENCE = {"reference_type": "Report", "reference_name": "Visits to close"}
MAX_LINES = 20


def get_recipients() -> list[str]:
	"""The enabled Dispatchers, else whoever can write visits."""
	has_role, user = frappe.qb.DocType("Has Role"), frappe.qb.DocType("User")
	dispatchers = (
		frappe.qb.from_(has_role)
		.join(user)
		.on(user.name == has_role.parent)
		.select(user.name)
		.distinct()
		.where(has_role.parenttype == "User")
		.where(has_role.role == ROLE)
		.where(user.enabled == 1)
		.where(user.user_type == "System User")
		# Administrator holds every role and is nobody's inbox
		.where(user.name != "Administrator")
		.orderby(user.name)
	).run(pluck="name")
	return dispatchers or visit_change_alerts.get_accepting_users()


def remind() -> None:
	"""Cron at 17:30, in the site's time zone."""
	update_todos(is_making_new=True)


def update_todos(is_making_new: bool = False) -> None:
	"""Brings the open ToDos up to date. Only the 17:30 job makes new ones; closing visits only refreshes them."""
	visits = visit_closing.get_open_visits(nowdate())
	users = get_recipients() if visits else []
	open_todos = frappe.get_all(
		"ToDo",
		filters={**REFERENCE, "status": "Open"},
		fields=["name", "allocated_to"],
		order_by="creation asc",
	)
	description = describe(visits) if visits else None
	kept = set()
	for row in open_todos:
		todo = frappe.get_doc("ToDo", row.name)
		if row.allocated_to in users and row.allocated_to not in kept:
			kept.add(row.allocated_to)
			todo.update({"description": description, "date": nowdate()})
		else:
			todo.status = "Closed"
		todo.save(ignore_permissions=True)
	if is_making_new:
		for user in set(users) - kept:
			make_todo(user, description)


def make_todo(user: str, description: str) -> None:
	frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": user,
			"description": description,
			"date": nowdate(),
			"priority": "High",
			**REFERENCE,
		}
	).insert(ignore_permissions=True)


def describe(visits: list) -> str:
	report = get_url_to_report("Visits to close", "Script Report", "Service Visit")
	heading = _("{0} visits are still open. Close them or say why they did not happen.").format(len(visits))
	lines = [get_line(visit) for visit in visits[:MAX_LINES]]
	if len(visits) > MAX_LINES:
		lines.append(_("and {0} more").format(len(visits) - MAX_LINES))
	items = "".join(f"<li>{line}</li>" for line in lines)
	list_name, note = _("Visits to close"), _("Today's visits are on that list from tomorrow.")
	return f'<p>{heading}</p><ul>{items}</ul><p><a href="{report}">{list_name}</a>. {note}</p>'


def get_line(visit) -> str:
	customer = frappe.db.get_value("Customer", visit.customer, "customer_name") or visit.customer
	link = get_url_to_form("Service Visit", visit.name)
	date_text = get_visit_date_text(visit.scheduled_date)
	return f'<a href="{link}">{visit.name}</a> {date_text}, {escape_html(customer)}'
