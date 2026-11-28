import frappe
from frappe.utils import nowdate

from portal.services import visits
from portal.services.profile import get_first_name


def get_home(customer: str) -> dict:
	"""Everything Home shows, in one request. The greeting names the person (the User), not the customer."""
	user = frappe.db.get_value("User", frappe.session.user, ["first_name", "full_name"], as_dict=True)
	return {
		"firstName": get_first_name(user),
		"nextVisit": get_next_visit(customer),
		"lastVisit": get_last_visit(customer),
	}


def get_next_visit(customer: str) -> dict | None:
	filters = {"status": "Upcoming", "scheduled_date": [">=", nowdate()]}
	return get_first_visit(customer, filters, "scheduled_date asc, window_start asc")


def get_last_visit(customer: str) -> dict | None:
	return get_first_visit(customer, {"status": "Completed"}, "scheduled_date desc, window_start desc")


def get_first_visit(customer: str, filters: dict, order_by: str) -> dict | None:
	names = frappe.get_all(
		"Service Visit",
		filters={"customer": customer, **filters},
		order_by=order_by,
		limit=1,
		pluck="name",
	)
	return visits.get_visit(names[0]) if names else None
