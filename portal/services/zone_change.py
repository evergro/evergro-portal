"""A property moved to a zone with another weekday: its untouched visits after the notice date are marked Rescheduled
and new ones are made on the new day, and the customer is told by email (spec 034 Decisions 4 to 6, spec 056 Decision 8).
Visits up to the notice date stay as they are. Nothing is deleted."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, format_date, getdate
from frappe_paystack.utils.recorded_email import send_recorded_email

from portal.services import notification_events, notifications, offer_subscription, properties
from portal.services.route_zones import get_first_zone_day
from portal.services.serializers import get_visit_date_text

SETTINGS = "Evergro Portal Settings"
TEMPLATE = "Visit day change"


def move_visits(address, method=None) -> None:
	"""Address on_update. Only a change between two zones with different weekdays moves anything."""
	before = address.get_doc_before_save()
	old_zone, new_zone = before and before.get("custom_route_zone"), address.get("custom_route_zone")
	if not old_zone or not new_zone or old_zone == new_zone:
		return
	old_day, new_day = (frappe.db.get_value("Route Zone", zone, "weekday") for zone in (old_zone, new_zone))
	if old_day == new_day:
		return
	notice_date = get_notice_date()
	subscriptions = get_running_subscriptions(address.name)
	for subscription in subscriptions:
		move_subscription_visits(subscription.name, notice_date)
	start_date = get_first_new_visit(subscriptions, notice_date) or get_first_zone_day(
		new_day, add_days(notice_date, 1)
	)
	for customer in {subscription.party for subscription in subscriptions}:
		send_notice(customer, address, old_day, new_day, start_date)
		# The bell's list and the push as well as the email (spec 049)
		notification_events.send_visit_day_changed(customer, address, new_day, start_date)


def move_subscription_visits(subscription: str, notice_date) -> None:
	"""The new day's visits are made first, then each old one is marked Rescheduled and points at the nearest new one.
	When none could be made (no crew, no rate: logged) the old visits stay, so the customer is never left without."""
	old_visits = get_movable_visits(subscription, notice_date)
	new_names = offer_subscription.make_first_visits(
		subscription, is_announced=False, replacing=tuple(old_visits)
	)
	if not new_names:
		return
	new_visits = frappe.get_all(
		"Service Visit", filters={"name": ["in", new_names]}, fields=["name", "scheduled_date"]
	)
	for name in old_visits:
		old = frappe.get_doc("Service Visit", name)
		target = min(
			new_visits, key=lambda new: abs(getdate(new.scheduled_date) - getdate(old.scheduled_date))
		)
		old.update(
			{
				"status": "Rescheduled",
				"rescheduled_to": target.name,
				"reason": _("Moved to {0}: your property's route day changed.").format(
					format_date(target.scheduled_date, "EEEE d MMMM")
				),
			}
		)
		old.save(ignore_permissions=True)


def get_first_new_visit(subscriptions: list, notice_date):
	"""The first visit on the new day. A week that kept its old visit gets no second one, so it can be a week later than
	the first new weekday after the notice."""
	dates = frappe.get_all(
		"Service Visit",
		filters={
			"subscription": ["in", [row.name for row in subscriptions] or [""]],
			"status": "Upcoming",
			"scheduled_date": [">", notice_date],
		},
		pluck="scheduled_date",
		order_by="scheduled_date asc",
		limit=1,
	)
	return dates[0] if dates else None


def get_notice_date():
	return add_days(getdate(), cint(frappe.db.get_single_value(SETTINGS, "zone_change_notice_days")))


def get_running_subscriptions(address: str) -> list:
	"""Only subscriptions that make their own visits: nothing would make new visits for the others."""
	return frappe.get_all(
		"Subscription",
		filters={
			"custom_service_address": address,
			"status": ["in", properties.RUNNING_STATUSES],
			"custom_create_service_visits": 1,
		},
		fields=["name", "party"],
	)


def get_movable_visits(subscription: str, notice_date) -> list[str]:
	"""Upcoming visits after the notice date that nobody has touched: no arrival, no photos, no crew hours."""
	visits = frappe.get_all(
		"Service Visit",
		filters={"subscription": subscription, "status": "Upcoming", "scheduled_date": [">", notice_date]},
		fields=["name", "arrival_time", "before_photo", "after_photo", "actual_man_hours"],
	)
	return [
		visit.name
		for visit in visits
		if not (visit.arrival_time or visit.before_photo or visit.after_photo or flt(visit.actual_man_hours))
	]


def send_notice(customer: str, address, old_day: str, new_day: str, start_date) -> None:
	"""One email from the Visit day change template, when the customer wants visit reminders by email."""
	# The Notification "Visit Day Changed" sends the same news once staff switch it on (spec 061)
	if frappe.db.get_value("Notification", "Visit Day Changed", "enabled"):
		return
	recipient = frappe.db.get_value("Customer", customer, "email_id") or get_portal_email(customer)
	if not recipient or not notifications.is_message_allowed(customer, "email", "reminders"):
		return
	template = frappe.get_doc("Email Template", TEMPLATE)
	values = {
		"customer_name": frappe.db.get_value("Customer", customer, "customer_name"),
		"property": properties.format_address(address),
		"old_weekday": old_day,
		"new_weekday": new_day,
		"start_date": get_visit_date_text(getdate(start_date)),
	}
	send_recorded_email(
		recipients=[recipient],
		subject=template.get_formatted_subject(values),
		message=template.get_formatted_response(values),
		reference_doctype="Address",
		reference_name=address.name,
	)


def get_portal_email(customer: str) -> str | None:
	return frappe.db.get_value(
		"Portal User", {"parent": customer, "parenttype": "Customer"}, "user", order_by="idx"
	)
