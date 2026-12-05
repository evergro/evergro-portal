"""Public holidays are never offered as a service day (spec 048 Decisions 8 and 9).

The days come from ERPNext's Holiday List of the default Company. The seed adds South Africa's public holidays from the
Public Holidays Act, only the dates a list lacks, so staff can still add an election day or remove one by hand."""

from datetime import date, timedelta

import frappe
from frappe.utils import getdate

LIST_NAME = "South Africa Public Holidays"
SEEDED_YEARS = (2026, 2027)
FIXED = (
	(1, 1, "New Year's Day"),
	(3, 21, "Human Rights Day"),
	(4, 27, "Freedom Day"),
	(5, 1, "Workers' Day"),
	(6, 16, "Youth Day"),
	(8, 9, "National Women's Day"),
	(9, 24, "Heritage Day"),
	(12, 16, "Day of Reconciliation"),
	(12, 25, "Christmas Day"),
	(12, 26, "Day of Goodwill"),
)
SUNDAY = 6


def get_holiday_list() -> str | None:
	company = frappe.defaults.get_global_default("company")
	return frappe.db.get_value("Company", company, "default_holiday_list") if company else None


def get_holidays(start, end) -> set:
	"""The dates between start and end (both included) on the default Company's Holiday List."""
	holiday_list = get_holiday_list()
	if not holiday_list:
		return set()
	dates = frappe.get_all(
		"Holiday",
		filters={"parent": holiday_list, "holiday_date": ["between", [getdate(start), getdate(end)]]},
		pluck="holiday_date",
	)
	return {getdate(day) for day in dates}


def is_holiday(day) -> bool:
	return getdate(day) in get_holidays(day, day)


def get_easter_sunday(year: int) -> date:
	"""The Anonymous Gregorian algorithm (Meeus, Jones, Butcher)."""
	a, b, c = year % 19, year // 100, year % 100
	d, e = b // 4, b % 4
	g = (8 * b + 13) // 25
	h = (19 * a + b - d - g + 15) % 30
	i, k = c // 4, c % 4
	l = (32 + 2 * e + 2 * i - h - k) % 7
	m = (a + 11 * h + 19 * l) // 433
	month = (h + l - 7 * m + 90) // 25
	return date(year, month, (h + l - 7 * m + 33 * month + 19) % 32)


def get_south_african_holidays(year: int) -> dict[date, str]:
	"""Date to name. A holiday on a Sunday adds the Monday after, unless that Monday is a holiday already."""
	easter = get_easter_sunday(year)
	days = {date(year, month, day): name for month, day, name in FIXED}
	days[easter - timedelta(days=2)] = "Good Friday"
	days[easter + timedelta(days=1)] = "Family Day"
	for day, name in sorted(days.items()):
		monday = day + timedelta(days=1)
		if day.weekday() == SUNDAY and monday not in days:
			days[monday] = f"{name} (observed)"
	return dict(sorted(days.items()))


def seed(years=SEEDED_YEARS) -> str | None:
	"""Adds the missing South African holidays of `years` to the default Company's list. Safe twice."""
	company = frappe.defaults.get_global_default("company")
	if not company:
		return None
	wanted = {day: name for year in years for day, name in get_south_african_holidays(year).items()}
	doc = get_or_make_list(company, min(wanted), max(wanted))
	present = {getdate(row.holiday_date) for row in doc.holidays}
	missing = {day: name for day, name in wanted.items() if day not in present}
	if not missing and doc.from_date <= min(wanted) and doc.to_date >= max(wanted):
		return doc.name
	doc.from_date = min(getdate(doc.from_date), min(wanted))
	doc.to_date = max(getdate(doc.to_date), max(wanted))
	for day, name in missing.items():
		doc.append("holidays", {"holiday_date": day, "description": name})
	doc.save(ignore_permissions=True)
	return doc.name


def get_or_make_list(company: str, first: date, last: date):
	name = frappe.db.get_value("Company", company, "default_holiday_list")
	if name:
		doc = frappe.get_doc("Holiday List", name)
		doc.from_date, doc.to_date = getdate(doc.from_date), getdate(doc.to_date)
		return doc
	if not frappe.db.exists("Holiday List", LIST_NAME):
		frappe.get_doc(
			{"doctype": "Holiday List", "holiday_list_name": LIST_NAME, "from_date": first, "to_date": last}
		).insert(ignore_permissions=True)
	frappe.db.set_value("Company", company, "default_holiday_list", LIST_NAME)
	doc = frappe.get_doc("Holiday List", LIST_NAME)
	doc.from_date, doc.to_date = getdate(doc.from_date), getdate(doc.to_date)
	return doc
