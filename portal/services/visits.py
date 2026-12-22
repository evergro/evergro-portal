import re

import frappe
from frappe import _
from frappe.query_builder import Case
from frappe.query_builder.functions import Extract, Max, Min
from frappe.utils import add_months, cint, get_first_day, get_last_day, getdate, nowdate

from portal.services import package_options, service_names, visit_hold, visit_progress
from portal.services.properties import get_property_text
from portal.services.serializers import serialize_visit
from portal.services.visit_changes import get_change_fields

MONTH_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
STATUSES = ("Upcoming", "Completed", "Skipped", "Rescheduled")
MAX_PAGE_LENGTH = 50


def get_options(customer: str) -> dict:
	visit = frappe.qb.DocType("Service Visit")
	first, last = (
		frappe.qb.from_(visit)
		.select(Min(visit.scheduled_date), Max(visit.scheduled_date))
		.where(visit.customer == customer)
	).run()[0]
	joined = getdate(frappe.db.get_value("Customer", customer, "creation"))
	next_month = add_months(get_first_day(nowdate()), 1)
	return {
		"firstMonth": format_month(min(filter(None, [joined, first and getdate(first)]))),
		"lastMonth": format_month(max(filter(None, [next_month, last and getdate(last)]))),
		"services": get_services(customer),
		"defaultVisitId": get_default_visit_id(customer),
		"reviewUrl": get_review_url(),
	}


def get_review_url() -> str | None:
	company = frappe.defaults.get_global_default("company")
	return (frappe.db.get_value("Company", company, "custom_google_review_url") if company else None) or None


def format_month(value) -> str:
	return getdate(value).strftime("%Y-%m")


def get_services(customer: str) -> list[dict]:
	codes = frappe.get_all(
		"Service Visit",
		filters={"customer": customer, "service": ["is", "set"]},
		pluck="service",
		distinct=True,
	)
	# Weekly and biweekly are two Items of one package, and the customer reads one name for both (spec 070)
	packages = {package_options.get_definition(code) for code in codes}
	services = [{"id": code, "name": service_names.get_item_label(code)} for code in packages]
	return sorted(services, key=lambda service: service["name"])


def get_default_visit_id(customer: str) -> str | None:
	"""The visit a desktop shows when none is chosen: the next one still to happen, else the latest."""
	upcoming = visit_progress.get_next_visit_name(customer)
	if upcoming:
		return upcoming
	latest = frappe.get_all(
		"Service Visit",
		filters={"customer": customer, "scheduled_date": ["<=", nowdate()]},
		order_by="scheduled_date desc",
		limit=1,
		pluck="name",
	) or frappe.get_all(
		"Service Visit", filters={"customer": customer}, order_by="scheduled_date desc", limit=1, pluck="name"
	)
	return latest[0] if latest else None


def list_visits(customer, month=None, status=None, service=None, year=None, start=0, page_length=20):
	visit = frappe.qb.DocType("Service Visit")
	query = frappe.qb.from_(visit).select(visit.name).where(visit.customer == customer)
	query = apply_filters(query, visit, month, status, service, year)
	if month:
		query = query.orderby(visit.scheduled_date)
	else:
		# Visits still to come first, soonest first. Everything else after, newest first: a visit nobody closed
		# must not sit on top (spec 072)
		is_ahead = get_ahead_condition(visit)
		upcoming_first = Case().when(is_ahead, 0).else_(1)
		upcoming_date = Case().when(is_ahead, visit.scheduled_date)
		query = (
			query.orderby(upcoming_first)
			.orderby(upcoming_date)
			.orderby(visit.scheduled_date, order=frappe.qb.desc)
		)
		query = query.limit(min(cint(page_length) or 20, MAX_PAGE_LENGTH)).offset(max(cint(start), 0))
	names = query.run(pluck="name")
	return [get_visit(name) for name in names]


def get_ahead_condition(visit):
	"""`visit_progress.is_ahead` as SQL, so the pages of the list come in the right order."""
	today = nowdate()
	is_finished = visit.arrival_time.isnotnull() & visit.finish_time.isnotnull()
	is_later = (visit.scheduled_date > today) | ((visit.scheduled_date == today) & is_finished.negate())
	return (visit.status == "Upcoming") & is_later


def apply_filters(query, visit, month, status, service, year):
	if month:
		if not MONTH_PATTERN.match(str(month)):
			frappe.throw(_("Month must look like 2026-11."), frappe.ValidationError)
		first = get_first_day(f"{month}-01")
		query = query.where(visit.scheduled_date.between(first, get_last_day(first)))
	if status:
		if status not in STATUSES:
			frappe.throw(_("Unknown status {0}.").format(status), frappe.ValidationError)
		query = query.where(visit.status == status)
	if service:
		query = query.where(visit.service.isin(package_options.get_items_of(service)))
	if year:
		query = query.where(Extract("year", visit.scheduled_date) == cint(year))
	return query


def get_visit_service_name(visit) -> str:
	if not visit.service:
		return ""
	label = service_names.get_item_label(visit.service)
	if not visit.subscription or not service_names.get_service_label(visit.service):
		return label
	visits = service_names.get_plan_visits(visit.subscription).get(visit.service)
	return service_names.add_frequency(label, visits)


def get_visit(name: str) -> dict:
	doc = frappe.get_doc("Service Visit", name)
	visit = serialize_visit(
		doc,
		property_text=get_property_text(doc.address),
		service_name=get_visit_service_name(doc),
		new_date=frappe.db.get_value("Service Visit", doc.rescheduled_to, "scheduled_date")
		if doc.rescheduled_to
		else None,
	)
	return {**visit, **get_change_fields(doc), **visit_hold.get_hold_fields(doc)}
