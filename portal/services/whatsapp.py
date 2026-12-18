"""WhatsApp messages to customers through `frappe_whatsapp` (spec 061, Decisions 9, 19 and 39).

Everything goes through `send_template`. The master switch `whatsapp_enabled` is off by default: then a message is only
written down as a dry run (a Comment on the record, with the phone masked). Quiet hours hold a message until the next
window; security messages ignore the hours and the customer's switches. The templates live in
`portal/config/whatsapp_templates.json`, the file the owner reviews and submits to Meta."""

import json
from datetime import datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

import frappe
from frappe import _
from frappe.utils import cint, get_datetime, to_timedelta

from portal.services import message_blocks, notifications
from portal.services.customer_notifications import get_customer_users

SETTINGS = "Evergro Portal Settings"
TEMPLATE_FILE = "config/whatsapp_templates.json"
SOUTH_AFRICA = ZoneInfo("Africa/Johannesburg")
QUEUED = "WhatsApp queued"
DRY_RUN = "WhatsApp dry run"
SENT = "WhatsApp sent"
FAILED = "WhatsApp failed"
# Values the sender fills from settings, so a caller cannot forget them and the line has one source
SETTING_VARIABLES = {"portal_url": "portal_url", "support_phone": "support_phone"}
MARKETING = "Marketing"


@lru_cache(maxsize=1)
def get_templates() -> dict[str, dict]:
	path = frappe.get_app_path("portal", TEMPLATE_FILE)
	with open(path, encoding="utf-8") as handle:
		return {row["name"]: row for row in json.load(handle)["templates"]}


def get_template_for_kind(kind: str) -> dict | None:
	"""The template an in-app notification kind is also sent as, if any."""
	for template in get_templates().values():
		if kind in template["kinds"]:
			return template
	return None


def normalise_phone(raw: str | None) -> str | None:
	"""Digits with the South African country code, or None when the number cannot be a mobile number."""
	digits = "".join(character for character in (raw or "") if character.isdigit())
	if digits.startswith("00"):
		digits = digits[2:]
	if digits.startswith("0") and len(digits) == 10:
		digits = "27" + digits[1:]
	return digits if 11 <= len(digits) <= 15 else None


def mask_phone(phone: str) -> str:
	return "*" * (len(phone) - 3) + phone[-3:]


def get_customer_phone(customer: str) -> str | None:
	"""The customer's mobile number, else the mobile number on one of its portal logins."""
	phone = normalise_phone(frappe.db.get_value("Customer", customer, "mobile_no"))
	for user in get_customer_users(customer):
		phone = phone or normalise_phone(frappe.db.get_value("User", user, "mobile_no"))
	return phone


def get_lead_phone(lead: str) -> str | None:
	return normalise_phone(frappe.db.get_value("CRM Lead", lead, "mobile_no"))


def get_phone(customer: str | None, lead: str | None, contact: str | None = None) -> str | None:
	"""A lead's phone, else the phone of the plan's "also tell" contact when `contact` is a Subscription, else the
	customer's."""
	if contact:
		from portal.services import plan_contact

		return plan_contact.get_contact_phone(contact)
	return get_lead_phone(lead) if lead else get_customer_phone(customer)


def get_send_window(settings) -> tuple[timedelta, timedelta]:
	return (
		to_timedelta(settings.whatsapp_send_from or "07:00:00"),
		to_timedelta(settings.whatsapp_send_until or "19:00:00"),
	)


def get_next_send_time(when: datetime, settings) -> datetime:
	"""`when` itself inside the window, else the start of the next window (South Africa time)."""
	start, end = get_send_window(settings)
	when = when.astimezone(SOUTH_AFRICA) if when.tzinfo else when.replace(tzinfo=SOUTH_AFRICA)
	midnight = when.replace(hour=0, minute=0, second=0, microsecond=0)
	if midnight + start <= when < midnight + end:
		return when
	if when < midnight + start:
		return midnight + start
	return midnight + timedelta(days=1) + start


def get_current_time() -> datetime:
	return datetime.now(SOUTH_AFRICA)


def get_variable_values(template: dict, values: dict, settings) -> list[str]:
	"""The values in the order of {{1}}, {{2}}...; a missing one stops the send, because Meta would reject it."""
	ordered = []
	for variable in template["variables"]:
		name = variable["name"]
		value = settings.get(SETTING_VARIABLES[name]) if name in SETTING_VARIABLES else values.get(name)
		if value in (None, ""):
			frappe.throw(_("WhatsApp template {0} needs a value for {1}.").format(template["name"], name))
		ordered.append(str(value))
	return ordered


def get_skip_reason(
	customer: str | None, template: dict, lead: str | None = None, contact: str | None = None
) -> str | None:
	"""Why this customer gets no WhatsApp, or None. Security messages skip the customer's switches. A lead has no
	switches: it consented to be contacted when it asked for a quote or joined the waitlist."""
	if not get_phone(customer, lead, contact):
		return "no phone"
	if lead or template["is_security"]:
		return None
	if template["setting"] and not notifications.is_message_allowed(
		customer, "WhatsApp", template["setting"]
	):
		return "opted out"
	return None


def send_template(
	customer: str | None,
	name: str,
	values: dict,
	document: tuple[str, str] | None = None,
	lead: str | None = None,
	contact: str | None = None,
) -> str:
	"""Sends template `name` to the customer's phone (or the CRM Lead's, when `lead` is given); returns `sent`,
	`dry_run`, `queued` or `skipped: <reason>`.

	A failure is logged and returned as `failed`, so the caller's own work (the Notification Log, a payment) goes on."""
	template = get_templates()[name]
	reason = get_skip_reason(customer, template, lead, contact)
	if reason:
		return f"skipped: {reason}"
	reference = document or (("CRM Lead", lead) if lead else ("Customer", customer))
	return deliver(customer, template, values, reference, lead, contact)


def deliver(
	customer: str | None,
	template: dict,
	values: dict,
	reference: tuple[str, str],
	lead: str | None = None,
	contact: str | None = None,
) -> str:
	settings = frappe.get_single(SETTINGS)
	phone = get_phone(customer, lead, contact)
	send_at = now_or_window_start(template, settings)
	if not cint(settings.whatsapp_enabled):
		record(reference, DRY_RUN, dry_run_text(template, phone, send_at))
		return "dry_run"
	if send_at > get_current_time():
		record(reference, QUEUED, json.dumps(queue_entry(customer, template, values, send_at, lead, contact)))
		return "queued"
	return send_now(customer or lead, template, values, phone, reference)


def now_or_window_start(template: dict, settings) -> datetime:
	now = get_current_time()
	return now if template["is_security"] else get_next_send_time(now, settings)


def dry_run_text(template: dict, phone: str, send_at: datetime) -> str:
	return (
		f"Would send template {template['name']} ({template['category']}) to {mask_phone(phone)} "
		f"at {send_at:%Y-%m-%d %H:%M} South Africa time. Nothing was sent."
	)


def queue_entry(
	customer: str | None,
	template: dict,
	values: dict,
	send_at: datetime,
	lead: str | None = None,
	contact: str | None = None,
) -> dict:
	# The contact is the plan's name, not a phone: the number is read when the message goes out
	return {
		"customer": customer,
		"lead": lead,
		"contact": contact,
		"template": template["name"],
		"values": values,
		"send_at": send_at.isoformat(),
	}


def record(reference: tuple[str, str], subject: str, content: str):
	return frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": reference[0],
			"reference_name": reference[1],
			"subject": subject,
			"content": content,
		}
	).insert(ignore_permissions=True)


def send_now(customer: str, template: dict, values: dict, phone: str, reference: tuple[str, str]) -> str:
	try:
		parameters = get_variable_values(template, values, frappe.get_single(SETTINGS))
		create_message(template, phone, parameters, reference)
	except Exception:
		# Template name and customer id only: no phone and no message text in the log
		frappe.log_error(
			title=f"WhatsApp send failed: {template['name']}",
			message=f"Customer {customer}\n{frappe.get_traceback()}",
		)
		return "failed"
	return "sent"


def create_message(template: dict, phone: str, parameters: list[str], reference: tuple[str, str]) -> None:
	template_record = frappe.db.get_value("WhatsApp Templates", {"template_name": template["name"]}, "name")
	if not template_record:
		frappe.throw(_("WhatsApp template {0} is not set up.").format(template["name"]))
	frappe.get_doc(
		{
			"doctype": "WhatsApp Message",
			"type": "Outgoing",
			"to": phone,
			"template": template_record,
			"content_type": "text",
			"body_param": json.dumps({str(index + 1): value for index, value in enumerate(parameters)}),
			"reference_doctype": reference[0],
			"reference_name": reference[1],
		}
	).insert(ignore_permissions=True)


def send_queued_messages() -> None:
	"""Cron: sends each queued message whose window has opened. A message queued while the switch was on and now
	found off becomes a dry run."""
	rows = frappe.get_all(
		"Comment",
		filters={"comment_type": "Info", "subject": QUEUED},
		fields=["name", "content", "reference_doctype", "reference_name"],
		order_by="creation asc",
	)
	for row in rows:
		entry = json.loads(row.content)
		if get_datetime(entry["send_at"]).astimezone(SOUTH_AFRICA) > get_current_time():
			continue
		template = get_templates()[entry["template"]]
		reference = (row.reference_doctype, row.reference_name)
		outcome = deliver(
			entry["customer"], template, entry["values"], reference, entry.get("lead"), entry.get("contact")
		)
		# The values can hold a one-time link, so the entry is emptied once it has been handled
		frappe.db.set_value(
			"Comment",
			row.name,
			{"subject": {"sent": SENT, "dry_run": DRY_RUN}.get(outcome, FAILED), "content": ""},
		)


def send_for_notification(
	customer: str, kind: str, values: dict, document: tuple[str, str], contact: str | None = None
) -> str | None:
	"""The WhatsApp copy of an in-app notification, when its kind has a template."""
	template = get_template_for_kind(kind)
	if not template:
		return None
	# The review ask is part of the message, so it is a template of its own (Meta cannot hide a part of one)
	name = template.get("review_variant") if values.get("review_link") else None
	return send_template(customer, name or template["name"], values, document, contact=contact)


def get_default_values(customer: str, title: str, body: str, link: str) -> dict:
	"""What `notify()` knows about the event; callers with more detail pass their own values."""
	name = frappe.db.get_value("Customer", customer, "customer_name") or ""
	# Meta needs a full address, and the callers' links are paths inside the portal
	return {
		"first_name": name.split(" ")[0],
		"title": title,
		"body": body,
		"link": message_blocks.get_portal_link(link),
	}
