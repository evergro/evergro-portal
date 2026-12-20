"""Our own Web Push (spec 044): VAPID keys made once on the server, one Web Push Subscription per browser.

A push is the customer's Notification Log sent to each browser of that login, only when the Push channel of the
customer's notification settings allows the kind. Frappe's push relay (spec 036's first plan) is the later fallback."""

import base64
import json

import frappe
from cryptography.hazmat.primitives import serialization
from frappe import _
from frappe.utils import get_url
from py_vapid import Vapid02
from pywebpush import WebPushException, webpush

from portal.evergro.doctype.web_push_subscription.web_push_subscription import get_name
from portal.services import notifications

SETTINGS = "Evergro Portal Settings"
SUBSCRIPTION = "Web Push Subscription"
LOG = "Notification Log"
# A day: a push older than that is no longer news (a phone that was off all day gets tomorrow's visit in time)
TIME_TO_LIVE_SECONDS = 24 * 60 * 60
EXPIRED_STATUSES = (404, 410)
ICON = "/assets/portal/portal/icons/icon-192.png"
BADGE = "/assets/portal/portal/icons/badge-96.png"


def make_keys() -> None:
	"""Makes the VAPID key pair when there is none. Safe twice: existing keys are never replaced."""
	if frappe.db.get_single_value(SETTINGS, "vapid_public_key"):
		return
	vapid = Vapid02()
	vapid.generate_keys()
	settings = frappe.get_single(SETTINGS)
	settings.vapid_public_key = encode(
		vapid.public_key.public_bytes(
			serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
		)
	)
	settings.vapid_private_key = vapid.private_pem().decode()
	# Only the keys change: a settings value the site never filled in must not stop a migrate
	settings.flags.ignore_validate = True
	settings.save(ignore_permissions=True)


def encode(raw: bytes) -> str:
	return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def get_public_key() -> str:
	"""The application server key the browser subscribes with. Public by design."""
	make_keys()
	return frappe.db.get_single_value(SETTINGS, "vapid_public_key")


def get_vapid() -> Vapid02:
	private_key = frappe.get_single(SETTINGS).get_password("vapid_private_key", raise_exception=False)
	if not private_key:
		frappe.throw(_("Push notifications have no keys yet. Run bench migrate."))
	return Vapid02.from_pem(private_key.encode())


def save_subscription(user: str, subscription: dict, user_agent: str | None) -> None:
	endpoint, keys = get_valid_subscription(subscription)
	name = get_name(endpoint)
	if frappe.db.exists(SUBSCRIPTION, name):
		# A browser that moved to another login belongs to the new login only
		frappe.db.set_value(
			SUBSCRIPTION, name, {"user": user, "p256dh": keys["p256dh"], "auth": keys["auth"]}
		)
		return
	frappe.get_doc(
		{
			"doctype": SUBSCRIPTION,
			"user": user,
			"endpoint": endpoint,
			"p256dh": keys["p256dh"],
			"auth": keys["auth"],
			"user_agent": (user_agent or "")[:140],
		}
	).insert(ignore_permissions=True)


def get_valid_subscription(subscription) -> tuple[str, dict]:
	if isinstance(subscription, str):
		subscription = json.loads(subscription)
	endpoint = (subscription or {}).get("endpoint") or ""
	keys = (subscription or {}).get("keys") or {}
	if not endpoint.startswith("https://") or not keys.get("p256dh") or not keys.get("auth"):
		frappe.throw(_("This browser's push subscription is not valid."), frappe.ValidationError)
	return endpoint, keys


def delete_subscription(user: str, endpoint: str) -> None:
	"""Only the user's own browser; an unknown endpoint is already gone."""
	name = get_name(endpoint or "")
	owner = frappe.db.get_value(SUBSCRIPTION, name, "user")
	if owner and owner != user:
		frappe.throw(_("Subscription not found."), frappe.PermissionError)
	if owner:
		frappe.delete_doc(SUBSCRIPTION, name, ignore_permissions=True)


def has_subscription(user: str, endpoint: str | None) -> bool:
	return bool(endpoint) and frappe.db.get_value(SUBSCRIPTION, get_name(endpoint), "user") == user


def send_logs(customer: str, setting_kind: str, logs: list[str]) -> None:
	"""Queues the push of new logs after the commit, so a failed push service never rolls back the event."""
	if not notifications.is_message_allowed(customer, "push", setting_kind):
		return
	frappe.enqueue(
		"portal.services.push.send_now", logs=logs, enqueue_after_commit=True, now=frappe.flags.in_test
	)


def send_now(logs: list[str]) -> int:
	"""Sends each log to every browser of its login; returns how many pushes were delivered."""
	sent = 0
	for log in frappe.get_all(
		LOG, filters={"name": ["in", logs]}, fields=["name", "for_user", "subject", "email_content", "link"]
	):
		payload = json.dumps(get_payload(log))
		for subscription in frappe.get_all(
			SUBSCRIPTION, filters={"user": log.for_user}, fields=["name", "endpoint", "p256dh", "auth"]
		):
			sent += send_one(subscription, payload)
	return sent


def get_payload(log) -> dict:
	separator = "&" if "?" in (log.link or "") else "?"
	return {
		"title": log.subject,
		"body": frappe.utils.strip_html(log.email_content or ""),
		"url": f"{log.link or '/portal'}{separator}notification={log.name}",
		"tag": log.name,
		"icon": ICON,
		"badge": BADGE,
	}


def send_one(subscription, payload: str) -> int:
	try:
		webpush(
			{
				"endpoint": subscription.endpoint,
				"keys": {"p256dh": subscription.p256dh, "auth": subscription.auth},
			},
			data=payload,
			vapid_private_key=get_vapid(),
			vapid_claims={"sub": get_contact()},
			ttl=TIME_TO_LIVE_SECONDS,
			timeout=10,
		)
		return 1
	except WebPushException as error:
		if error.response is not None and error.response.status_code in EXPIRED_STATUSES:
			# The browser unsubscribed or the push service forgot it: it will never accept a push again
			frappe.delete_doc(SUBSCRIPTION, subscription.name, ignore_permissions=True, force=True)
			return 0
		frappe.log_error(
			title="Push notification failed", reference_doctype=SUBSCRIPTION, reference_name=subscription.name
		)
		return 0


def get_contact() -> str:
	"""Who push services may contact about our pushes: the site's own address (https on production)."""
	return get_url()
