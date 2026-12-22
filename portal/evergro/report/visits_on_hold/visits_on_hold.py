import frappe
from frappe import _
from frappe.utils import flt, nowdate

from portal.services import visit_hold

STAFF_ROLES = ("System Manager", "Sales Manager", "Sales User")


def execute(filters: dict | None = None):
	"""Every customer tagged Service Paused: who is held, or would be once the switch is on (spec 069)."""
	frappe.only_for(STAFF_ROLES)
	customers = sorted(visit_hold.service_pause.get_paused_customers())
	rows = [get_row(customer) for customer in customers]
	message = (
		_("The hold is on: these customers' upcoming visits are not worked.")
		if visit_hold.is_enabled()
		else _("The hold is off. Turn it on in Evergro Portal Settings to hold these customers' visits.")
	)
	return get_columns(), rows, message


def get_row(customer: str) -> dict:
	invoices = frappe.get_all(
		"Sales Invoice",
		filters={
			"customer": customer,
			"docstatus": 1,
			"is_return": 0,
			"outstanding_amount": [">", 0],
			"due_date": ["<", nowdate()],
		},
		fields=["outstanding_amount", "due_date"],
		order_by="due_date asc",
	)
	visits = frappe.get_all(
		"Service Visit",
		filters={"customer": customer, "status": "Upcoming"},
		fields=["name", "scheduled_date"],
		order_by="scheduled_date asc",
	)
	upcoming = [visit for visit in visits if str(visit.scheduled_date) >= nowdate()]
	return {
		"customer": customer,
		"held_since": visit_hold.get_held_since(customer),
		"overdue_amount": sum(flt(invoice.outstanding_amount) for invoice in invoices),
		"oldest_due_date": invoices[0].due_date if invoices else None,
		"upcoming_visits": len(upcoming),
		"next_visit": upcoming[0].scheduled_date if upcoming else None,
		"passed_on_hold": sum(visit_hold.is_marked(visit.name) for visit in visits),
	}


def get_columns() -> list[dict]:
	columns = [
		("customer", _("Customer"), "Link", 200),
		("held_since", _("Tagged since"), "Date", 110),
		("overdue_amount", _("Overdue"), "Currency", 120),
		("oldest_due_date", _("Oldest due date"), "Date", 120),
		("upcoming_visits", _("Upcoming visits"), "Int", 120),
		("next_visit", _("Next visit"), "Date", 110),
		("passed_on_hold", _("Days passed on hold"), "Int", 150),
	]
	return [
		{
			"fieldname": fieldname,
			"label": label,
			"fieldtype": fieldtype,
			"width": width,
			**({"options": "Customer"} if fieldtype == "Link" else {}),
		}
		for fieldname, label, fieldtype, width in columns
	]
