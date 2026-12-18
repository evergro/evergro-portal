"""The customer's notifications (spec 044): one standard Notification Log per login, read by the bell's list and sent
as a push from the same row, so the two never disagree."""

from zoneinfo import ZoneInfo

import frappe
from frappe import _

from portal.hooks import CUSTOMER_NOTIFICATION_TYPES


def get_site_zone() -> ZoneInfo:
	return ZoneInfo(frappe.utils.get_system_timezone())


LOG = "Notification Log"
LIST_LENGTH = 50
# The customer's notification setting (spec 011) that each kind obeys (spec 044 Decision 5)
SETTING_KINDS = {
	"Visit Tomorrow": "reminders",
	"Visit Moved": "reminders",
	"Visit Done": "completed",
	"Invoice Issued": "invoices",
	"Payment Received": "invoices",
	"Member Offer": "promotions",
	"Referral Added": "referrals",
	"Referral Active": "referrals",
	# Spec 049 Decision 7: visits are reminders, money and the account are payment receipts and reminders
	"Quote Sent": "invoices",
	"Pre-pay Lapsed": "invoices",
	"Card Saved": "invoices",
	"Payment Failed": "invoices",
	"Invoice Overdue": "invoices",
	"Service Paused": "invoices",
	"Visit Scheduled": "reminders",
	"Visit Skipped": "reminders",
	"Visit Change Requested": "reminders",
	"Visit Day Changed": "reminders",
	"Plan Started": "invoices",
	"Plan Changed": "invoices",
	"Billing Day Changed": "invoices",
	"Card Expiring": "invoices",
	"Referral Reward": "referrals",
	# Spec 061 Phase 6: the pause, cancel, rain and credit messages
	"Plan Paused": "invoices",
	"Plan Resume Reminder": "invoices",
	"Plan Cancelled": "invoices",
	"Visit Rain Delay": "reminders",
	"Visit Credit": "reminders",
	"Winter Rest Heads-up": "reminders",
	"Winter Rest Welcome Back": "reminders",
	"Plan Resumed": "invoices",
}


def get_customer_users(customer: str) -> list[str]:
	return frappe.get_all("Portal User", filters={"parenttype": "Customer", "parent": customer}, pluck="user")


def notify(
	customer: str,
	kind: str,
	title: str,
	body: str,
	link: str,
	document,
	is_once: bool = True,
	whatsapp_values: dict | None = None,
	has_whatsapp: bool = True,
) -> list[str]:
	"""Writes the notification for each login of the customer and pushes it where allowed; returns the new logs.

	`document` is the (doctype, name) the event is about. With `is_once`, a login gets one log per kind and record.
	A kind with a WhatsApp template is also sent there (spec 061 Decision 39), with `whatsapp_values` for its variables,
	unless `has_whatsapp` is off for an event the template does not fit (a declined request)."""
	if kind not in SETTING_KINDS:
		frappe.throw(_("Unknown kind of notification."), frappe.ValidationError)
	document_type, document_name = document
	logs = []
	for user in get_customer_users(customer):
		if is_once and has_log(user, kind, document_type, document_name):
			continue
		logs.append(
			frappe.get_doc(
				{
					"doctype": LOG,
					"for_user": user,
					"type": kind,
					"subject": title,
					"email_content": body,
					"link": link,
					"document_type": document_type,
					"document_name": document_name,
				}
			)
			.insert(ignore_permissions=True)
			.name
		)
	if logs:
		from portal.services import push

		push.send_logs(customer, SETTING_KINDS[kind], logs)
		if has_whatsapp:
			send_whatsapp(customer, kind, title, body, link, document, whatsapp_values)
			send_to_also_notify(customer, kind, title, body, link, document, whatsapp_values)
	return logs


def send_whatsapp(customer, kind, title, body, link, document, values) -> None:
	from portal.services import whatsapp

	if whatsapp.get_template_for_kind(kind):
		defaults = whatsapp.get_default_values(customer, title, body, link)
		whatsapp.send_for_notification(customer, kind, {**defaults, **(values or {})}, document)


def send_to_also_notify(customer, kind, title, body, link, document, values) -> None:
	"""A visit message also goes by WhatsApp to the plan's "also tell" contact, in their own name (spec 061 Decision 20).
	The review ask is left out: it is the customer's own."""
	from portal.services import plan_contact, whatsapp

	if kind not in plan_contact.VISIT_KINDS or not whatsapp.get_template_for_kind(kind):
		return
	subscription = plan_contact.get_visit_subscription(document)
	if not subscription or not plan_contact.get_contact_phone(subscription):
		return
	name = frappe.db.get_value("Subscription", subscription, plan_contact.NAME)
	defaults = whatsapp.get_default_values(customer, title, body, link)
	own = {key: value for key, value in (values or {}).items() if key != "review_link"}
	whatsapp.send_for_notification(
		customer, kind, {**defaults, **own, "first_name": name.split(" ")[0]}, document, contact=subscription
	)


def has_log(user: str, kind: str, document_type: str, document_name: str) -> bool:
	filters = {"for_user": user, "type": kind, "document_type": document_type, "document_name": document_name}
	return bool(frappe.db.exists(LOG, filters))


def get_list(user: str) -> dict:
	rows = frappe.get_all(
		LOG,
		filters={"for_user": user, "type": ["in", CUSTOMER_NOTIFICATION_TYPES]},
		fields=[
			"name",
			"type",
			"subject",
			"email_content",
			"link",
			"read",
			"creation",
			"document_type",
			"document_name",
		],
		order_by="creation desc",
		limit=LIST_LENGTH,
	)
	return {"unread": get_unread_count(user), "items": [serialize(row) for row in rows]}


def serialize(row) -> dict:
	from portal.services import notification_versions

	# Resolved now and not stored, so old rows follow an amendment (spec 053)
	values = notification_versions.refresh(row)
	return {
		"id": row.name,
		"kind": frappe.scrub(row.type),
		"title": values["title"],
		"body": frappe.utils.strip_html(values["body"]),
		"link": values["link"],
		"isRead": bool(row.read),
		# With the site's time zone, so a phone in another zone still says the right "2h ago"
		"createdAt": frappe.utils.get_datetime(row.creation).replace(tzinfo=get_site_zone()).isoformat(),
	}


def get_unread_count(user: str) -> int:
	return frappe.db.count(LOG, {"for_user": user, "type": ["in", CUSTOMER_NOTIFICATION_TYPES], "read": 0})


def mark_read(user: str, name: str) -> None:
	"""Only the user's own row: another user's id reads as not found, so ids cannot be probed."""
	if frappe.db.get_value(LOG, name, "for_user") != user:
		frappe.throw(_("Notification not found."), frappe.PermissionError)
	frappe.db.set_value(LOG, name, "read", 1, update_modified=False)


def mark_all_read(user: str) -> None:
	frappe.db.set_value(
		LOG,
		{"for_user": user, "type": ["in", CUSTOMER_NOTIFICATION_TYPES], "read": 0},
		"read",
		1,
		update_modified=False,
	)
