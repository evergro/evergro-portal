"""Login with an email link for customers (spec 061, brief item 12).

Frappe's own `send_login_link` and `login_via_key` do the work: a 15 minute one-time key in an email. This adds three
things: only a customer is sent a link, the answer never says whether the email is a login, and the customer lands
on the page they asked for. A login by link from a new device sends the new-device email like any other login."""

import frappe
from frappe.rate_limiter import rate_limit
from frappe.www import login

from portal.routing import get_dashboard_url
from portal.services.login_security import is_customer_login

REDIRECT_KEY = "portal_login_link_redirect"
MAX_REDIRECT_LENGTH = 300


def get_safe_path(path: str | None) -> str | None:
	"""A path on this site only: "//host" and "/\\host" would send the person to another site."""
	if not isinstance(path, str) or len(path) > MAX_REDIRECT_LENGTH:
		return None
	if not path.startswith("/") or path.startswith(("//", "/\\")) or "\n" in path or "\r" in path:
		return None
	return path


def get_expiry_seconds() -> int:
	return int(frappe.get_system_settings("login_with_email_link_expiry") or 10) * 60


def remember_redirect(user: str, path: str | None) -> None:
	path = get_safe_path(path)
	if path:
		frappe.cache.set_value(f"{REDIRECT_KEY}:{user}", path, expires_in_sec=get_expiry_seconds())


def request_login_link(email: str, redirect_to: str | None = None) -> None:
	"""Sends the link to a customer's login. A stranger, a staff member or a missing user gets nothing, silently."""
	email = (email or "").strip().lower()
	if not email or not frappe.db.exists("User", email) or not is_customer_login(email):
		return
	if not frappe.get_system_settings("login_with_email_link"):
		return
	remember_redirect(email, redirect_to)
	# What Frappe's send_login_link does, minus its own rate limit: that one only runs for customers, which would
	# show a stranger which emails are customers. The limit is on our endpoint, before any lookup
	frappe.enqueue(login._send_login_link, queue="short", email=email, lang=frappe.local.lang)


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=login.get_login_with_email_link_ratelimit, seconds=60 * 60)
def send_login_link(email: str, redirect_to: str | None = None) -> dict:
	"""The same answer for every email, so nobody can test which emails are customers. Frappe limits how often."""
	request_login_link(email, redirect_to)
	return {"sent": True}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def login_via_key(key: str):
	"""Frappe's login by key, then a customer goes to the page they asked for, else to the portal and not /me."""
	login.login_via_key(key)
	user = frappe.session.user
	if user == "Guest" or not is_customer_login(user):
		return
	cache_key = f"{REDIRECT_KEY}:{user}"
	path = get_safe_path(frappe.cache.get_value(cache_key)) or get_dashboard_url(user)
	frappe.cache.delete_value(cache_key)
	frappe.local.response["location"] = frappe.utils.get_url(path)
