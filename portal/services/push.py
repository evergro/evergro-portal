"""Push notifications for visits (spec 036 Phase 2): the visit tomorrow and the visit done.

They go through Frappe v15's push relay (Push Notification Settings), and only when the relay is enabled and the
customer allowed that kind of message on the Push channel. The relay needs credentials from Frappe Cloud and a public
site, so on dev nothing is sent (spec 036 Phase 2 is Blocked until the owner enables it)."""

import frappe
from frappe import _
from frappe.push_notification import PushNotification
from frappe.utils import add_days, formatdate, getdate

from portal.services import notifications

PROJECT = "evergro-portal"
VISIT = "Service Visit"


def is_relay_enabled() -> bool:
	return PushNotification(PROJECT).is_enabled()


def get_customer_users(customer: str) -> list[str]:
	return frappe.get_all("Portal User", filters={"parenttype": "Customer", "parent": customer}, pluck="user")


def send_to_customer(customer: str, kind: str, title: str, body: str, link: str) -> int:
	"""Sends to each portal login of the customer; returns how many were queued. Never to another customer."""
	if not is_relay_enabled() or not notifications.is_message_allowed(customer, "push", kind):
		return 0
	relay = PushNotification(PROJECT)
	sent = 0
	for user in get_customer_users(customer):
		try:
			sent += bool(relay.send_notification_to_user(user, title, body, link=link))
		except Exception:
			# One failed relay call must not stop the other customers' reminders or a visit being saved
			frappe.log_error(
				title="Push notification failed", reference_doctype="Customer", reference_name=customer
			)
	return sent


def send_completed(visit, method=None) -> None:
	"""Service Visit on_update: once, when the visit becomes Completed."""
	before = visit.get_doc_before_save()
	if visit.status != "Completed" or (before and before.status == "Completed"):
		return
	send_to_customer(
		visit.customer,
		"completed",
		_("Your garden is done"),
		_("The crew finished today's visit. See the photos."),
		f"/portal/schedule/{visit.name}",
	)


def send_reminders() -> None:
	"""Daily: every Upcoming visit tomorrow."""
	if not is_relay_enabled():
		return
	tomorrow = add_days(getdate(), 1)
	for visit in frappe.get_all(
		VISIT, filters={"status": "Upcoming", "scheduled_date": tomorrow}, fields=["name", "customer"]
	):
		send_to_customer(
			visit.customer,
			"reminders",
			_("We come tomorrow"),
			_("Your Evergro crew visits on {0}.").format(formatdate(tomorrow, "EEEE d MMMM")),
			f"/portal/schedule/{visit.name}",
		)
