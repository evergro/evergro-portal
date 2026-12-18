"""A running plan on a priced property, for the pause, change, cancel, closure and credit tests (spec 061 Phase 6)."""

import frappe
from frappe.utils import add_days, getdate

from portal.services import property_plan
from portal.tests.payment_utils import make_card
from portal.tests.test_offer_subscription import make_priced_property
from portal.tests.test_property_plan import clear_subscriptions

SETTINGS = "Evergro Portal Settings"
SERVICE_VISIT = "Service Visit"


def make_running_plan(email: str, line: str, package: str = "PKG-STANDARD", frequency: str = "Weekly"):
	"""Returns (customer, address, subscription). The plan starts on the zone's first start day."""
	customer, address = make_priced_property(email, line)
	clear_subscriptions(address)
	frappe.db.delete("Paystack Customer Authorization", {"customer": customer})
	frappe.db.delete("Service Closure", {"parent": SETTINGS})
	# Visits need a target rate for their time budget (spec 006)
	company = frappe.defaults.get_global_default("company")
	frappe.db.set_value("Company", company, "custom_default_target_hourly_rate", 200)
	make_card(customer)
	frappe.db.set_value("Paystack Customer Authorization", {"customer": customer}, "recurring_consent", 1)
	start = property_plan.get_offer(address, customer)["startDates"][0]
	property_plan.start_plan(address, customer, package, frequency, [], start)
	name = frappe.db.get_value(
		"Subscription", {"custom_service_address": address, "status": ["!=", "Cancelled"]}
	)
	# A name freed by an earlier run must not bring its pause history back
	frappe.db.delete("Comment", {"reference_doctype": "Subscription", "reference_name": name})
	return customer, address, name


def set_closure(start, end) -> None:
	settings = frappe.get_single(SETTINGS)
	settings.set("service_closures", [])
	settings.append("service_closures", {"from_date": start, "to_date": end})
	settings.save(ignore_permissions=True)


def get_visit_dates(subscription: str, statuses=("Upcoming",)) -> list:
	return sorted(
		getdate(day)
		for day in frappe.get_all(
			SERVICE_VISIT,
			filters={"subscription": subscription, "status": ["in", list(statuses)]},
			pluck="scheduled_date",
		)
	)


def days_from_today(days: int):
	return add_days(getdate(), days)
