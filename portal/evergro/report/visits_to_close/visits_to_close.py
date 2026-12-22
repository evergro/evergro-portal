import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from portal.services import visit_closing, visit_hold
from portal.services.serializers import RANGE_DASH, format_time, get_team_text

STAFF_ROLES = ("System Manager", "Sales Manager", "Dispatcher")


def execute(filters: dict | None = None):
	"""Upcoming visits up to today, in the site's time zone, so the day can be closed the same day (spec 072)."""
	frappe.only_for(STAFF_ROLES)
	visits = visit_closing.get_open_visits(nowdate())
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
		# The link shows the customer's code (spec 022); the office knows people by name
		"customer_name": frappe.db.get_value("Customer", visit.customer, "customer_name"),
		"property": address.address_line1 if address else None,
		"zone": address.custom_route_zone if address else None,
		"window": get_window(visit),
		"crew": get_crew(visit.name),
		"arrival_time": visit.arrival_time,
		"finish_time": visit.finish_time,
		"note": get_note(visit),
	}


def get_window(visit) -> str | None:
	times = [format_time(value) for value in (visit.window_start, visit.window_end) if value is not None]
	return RANGE_DASH.join(times) or None


def get_crew(visit: str) -> str | None:
	names = frappe.get_all(
		"Service Visit Crew Member", filters={"parent": visit}, pluck="employee_name", order_by="idx asc"
	)
	return get_team_text([name for name in names if name])


def get_note(visit) -> str:
	if visit_hold.get_hold(visit):
		return _("On hold")
	if visit.customer_request == "Reschedule requested":
		return _("Asked to move")
	is_waiting = getdate(visit.scheduled_date) == getdate() and not visit.arrival_time
	return _("Today, no arrival yet") if is_waiting else ""


def get_columns() -> list[dict]:
	columns = [
		("visit", _("Visit"), "Link", "Service Visit", 145),
		("scheduled_date", _("Date"), "Date", None, 110),
		("customer", _("Customer"), "Link", "Customer", 100),
		("customer_name", _("Name"), "Data", None, 160),
		("property", _("Property"), "Data", None, 165),
		("zone", _("Zone"), "Link", "Route Zone", 130),
		("window", _("Window"), "Data", None, 110),
		("crew", _("Crew"), "Data", None, 150),
		("arrival_time", _("Arrived"), "Time", None, 80),
		("finish_time", _("Finished"), "Time", None, 90),
		("note", _("Check first"), "Data", None, 170),
	]
	return [
		{"fieldname": name, "label": label, "fieldtype": kind, "options": options, "width": width}
		for name, label, kind, options, width in columns
	]
