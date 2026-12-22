import frappe
from frappe import _
from frappe.utils import add_days, nowdate

from portal.services import visit_closing, visit_hold

STAFF_ROLES = ("System Manager", "Sales Manager", "Dispatcher")


def execute(filters: dict | None = None):
	"""Upcoming visits dated before today, in the site's time zone (spec 072)."""
	frappe.only_for(STAFF_ROLES)
	visits = visit_closing.get_open_visits(add_days(nowdate(), -1))
	return get_columns(), [get_row(visit) for visit in visits]


def get_row(visit) -> dict:
	address = frappe.db.get_value(
		"Address", visit.address, ["address_line1", "custom_route_zone"], as_dict=True
	)
	visit.status = "Upcoming"
	return {
		"visit": visit.name,
		"scheduled_date": visit.scheduled_date,
		"customer": visit.customer,
		"property": address.address_line1 if address else None,
		"zone": address.custom_route_zone if address else None,
		"arrival_time": visit.arrival_time,
		"finish_time": visit.finish_time,
		"note": get_note(visit),
	}


def get_note(visit) -> str:
	if visit_hold.get_hold(visit):
		return _("On hold")
	return _("Asked to move") if visit.customer_request == "Reschedule requested" else ""


def get_columns() -> list[dict]:
	columns = [
		("visit", _("Visit"), "Link", "Service Visit", 150),
		("scheduled_date", _("Date"), "Date", None, 110),
		("customer", _("Customer"), "Link", "Customer", 200),
		("property", _("Property"), "Data", None, 220),
		("zone", _("Zone"), "Link", "Route Zone", 140),
		("arrival_time", _("Arrived"), "Time", None, 90),
		("finish_time", _("Finished"), "Time", None, 90),
		("note", _("Check first"), "Data", None, 130),
	]
	return [
		{"fieldname": name, "label": label, "fieldtype": kind, "options": options, "width": width}
		for name, label, kind, options, width in columns
	]
