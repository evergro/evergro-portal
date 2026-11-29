import frappe
from frappe.utils import add_days, getdate, nowdate

from portal.services import visits
from portal.services.profile import get_first_name

# A reschedule shows from this many days before the original date
RESCHEDULE_NOTICE_DAYS = 7
# A skipped visit shows until this many days after its date
SKIPPED_NOTICE_DAYS = 2


def get_home(customer: str) -> dict:
	"""Everything Home shows, in one request. The greeting names the person (the User), not the customer."""
	user = frappe.db.get_value("User", frappe.session.user, ["first_name", "full_name"], as_dict=True)
	return {
		"firstName": get_first_name(user),
		"nextVisit": get_next_visit(customer),
		"lastVisit": get_last_visit(customer),
		"notice": get_notice(customer),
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


def get_notice(customer: str) -> dict | None:
	"""The rescheduled or skipped visit to tell the customer about. When there are several, the soonest one."""
	candidates = [*get_rescheduled_for_notice(customer), *get_skipped_for_notice(customer)]
	if not candidates:
		return None
	return visits.get_visit(min(candidates, key=lambda visit: (getdate(visit[1]), visit[0]))[0])


def get_rescheduled_for_notice(customer: str):
	"""From a week before the original date until the new date has passed, however the new visit ended."""
	today = getdate(nowdate())
	visit, new_visit = frappe.qb.DocType("Service Visit"), frappe.qb.DocType("Service Visit").as_("new_visit")
	query = (
		frappe.qb.from_(visit)
		.join(new_visit)
		.on(new_visit.name == visit.rescheduled_to)
		.select(visit.name, visit.scheduled_date)
		.where(visit.customer == customer)
		.where(visit.status == "Rescheduled")
		.where(visit.scheduled_date <= add_days(today, RESCHEDULE_NOTICE_DAYS))
		.where(new_visit.scheduled_date >= today)
	)
	return query.run()


def get_skipped_for_notice(customer: str):
	return frappe.get_all(
		"Service Visit",
		filters={
			"customer": customer,
			"status": "Skipped",
			"scheduled_date": [">=", add_days(nowdate(), -SKIPPED_NOTICE_DAYS)],
		},
		fields=["name", "scheduled_date"],
		as_list=True,
	)
