"""The visit count on a subscription invoice (spec 061 Decision 26).

An August invoice with no visit must not look like a charge for nothing, so every subscription invoice says how many
visits the period holds and how many were delivered this year. The lines go in the first item's description, which every
print format shows, unlike the invoice's remarks."""

import frappe
from frappe import _
from frappe.utils import getdate

from portal.services import closures, missing_visits, plan_pause

VISIT = "Service Visit"


def get_period_text(subscription, start, end) -> str:
	count = len(missing_visits.get_expected_days(subscription, getdate(start), getdate(end)))
	if count:
		return _("{0} visits this billing period.").format(count)
	if closures.overlaps_closure(start, end):
		return _(
			"No visits this billing period, because of our winter rest. Your monthly price stays the same."
		)
	return _("No visits this billing period.")


def get_delivered_text(subscription) -> str:
	today = getdate()
	count = frappe.db.count(
		VISIT,
		{
			"subscription": subscription.name,
			"status": "Completed",
			"scheduled_date": ["between", [today.replace(month=1, day=1), today]],
		},
	)
	return _("{0} visits delivered so far this year.").format(count)


def add_visit_count(invoice, method=None) -> None:
	"""Sales Invoice before_validate: a new subscription invoice for a period that has visits."""
	if (
		not invoice.get("subscription")
		or invoice.is_return
		or invoice.get("amended_from")
		or not invoice.is_new()
		or not invoice.items
		or not (invoice.get("from_date") and invoice.get("to_date"))
	):
		return
	subscription = frappe.get_doc("Subscription", invoice.subscription)
	if plan_pause.is_paused_on(subscription, invoice.from_date):
		return
	try:
		lines = [
			get_period_text(subscription, invoice.from_date, invoice.to_date),
			get_delivered_text(subscription),
		]
	except frappe.ValidationError:
		# A plan with no service address, zone or weekly cadence has no visit count to show. The invoice still goes out
		frappe.clear_messages()
		frappe.log_error(title=f"Visit count not added to the invoice of {subscription.name}")
		return
	first = invoice.items[0]
	first.description = "<br>".join(filter(None, [first.get("description"), *lines]))
