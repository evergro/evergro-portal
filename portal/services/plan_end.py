"""Staff cancel a plan in Desk: its visits end with it (spec 067).

Visits up to the end of the month already paid for stay. Every later Upcoming visit is marked Skipped, or every one
when staff choose to stop at once. One message tells the customer, not one for each visit."""

import frappe
from frappe import _
from frappe.utils import getdate

from portal.services import customer_notifications, plan_access, visit_changes
from portal.services.serializers import get_visit_date_text

VISIT = "Service Visit"
REASON = _("Plan ended")


def get_visits_to_skip(subscription, skip_all: bool) -> list[str]:
	"""Only Upcoming visits: a completed, in progress, skipped or moved visit is history, and a visit the pause skipped
	is already Skipped."""
	filters = {"subscription": subscription.name, "status": "Upcoming"}
	if not skip_all:
		filters["scheduled_date"] = [">", plan_access.get_paid_until(subscription)]
	return frappe.get_all(VISIT, filters=filters, pluck="name", order_by="scheduled_date asc")


def end_visits(subscription, skip_all: bool = False) -> int:
	"""Skips the visits the cancel ends, tells the customer once and returns how many were skipped."""
	names = get_visits_to_skip(subscription, bool(skip_all))
	for name in names:
		visit_changes.mark_skipped(name, REASON)
	if names:
		send_plan_ended(subscription, names)
	return len(names)


def send_plan_ended(subscription, names: list[str]) -> None:
	first = frappe.db.get_value(VISIT, names[0], "scheduled_date")
	customer_notifications.notify(
		subscription.party,
		"Visit Skipped",
		_("Visits skipped"),
		_("Your plan at {0} has ended, so we have skipped your {1} visits from {2}.").format(
			plan_access.get_property_text(subscription),
			len(names),
			get_visit_date_text(getdate(first)),
		),
		plan_access.get_plan_link(subscription),
		("Subscription", subscription.name),
	)
