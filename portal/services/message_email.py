"""Customer emails sent by Notifications (spec 061, Decision 36).

`notify()` writes a Notification Log for each login. A Notification on the Notification Log of one type then sends the
email, so staff read and edit the words in the Notification list. Frappe makes a Communication for each of these
sends; the hooks here point that Communication at the Customer and keep the customer's own switches."""

import json

import frappe

from portal.hooks import CUSTOMER_NOTIFICATION_TYPES
from portal.services import notifications
from portal.services.customer_notifications import SETTING_KINDS

# A card change is sent whatever the customer's switches say, because it is how they find out it was not them
SECURITY_KINDS = ("Card Saved", "Plan Cancelled")


def get_customer_of_user(user: str) -> str | None:
	return frappe.db.get_value("Portal User", {"parenttype": "Customer", "user": user}, "parent")


def set_email_recipient(log, method=None) -> None:
	"""Notification Log before_insert: the login's address, only when the customer takes this kind by email."""
	if log.type not in CUSTOMER_NOTIFICATION_TYPES:
		return
	customer = get_customer_of_user(log.for_user)
	if not customer:
		return
	is_allowed = log.type in SECURITY_KINDS or notifications.is_message_allowed(
		customer, "email", SETTING_KINDS[log.type]
	)
	if is_allowed:
		log.custom_email_to = frappe.db.get_value("User", log.for_user, "email") or log.for_user


def point_communication_at_customer(communication, method=None) -> None:
	"""Communication before_insert: the email a Notification sent for a Notification Log shows on the Customer."""
	if communication.reference_doctype != "Notification Log":
		return
	user = frappe.db.get_value("Notification Log", communication.reference_name, "for_user")
	customer = get_customer_of_user(user) if user else None
	if customer:
		communication.reference_doctype = "Customer"
		communication.reference_name = customer


def get_shipped_names() -> list[str]:
	"""The Notifications this app ships, from its fixture."""
	with open(frappe.get_app_path("portal", "fixtures", "notification.json")) as file:
		return [row["name"] for row in json.load(file)]


def remember_message_switches() -> None:
	"""before_migrate. A migrate imports the fixture over the site's Notifications, which would turn off again what
	staff switched on. The app owns the words, the site owns the switch."""
	names = get_shipped_names()
	frappe.flags.message_switches = frappe.get_all(
		"Notification", filters={"name": ["in", names]}, fields=["name", "enabled"]
	)


def restore_message_switches() -> None:
	"""after_migrate: each Notification that existed before the migrate gets its switch back."""
	for row in frappe.flags.pop("message_switches", None) or []:
		frappe.db.set_value("Notification", row.name, "enabled", row.enabled)
	# Frappe keeps the enabled Notifications of each doctype in the cache
	frappe.cache.delete_key("notifications")
