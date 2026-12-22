"""Login and password security messages for customers (spec 061, brief items 11 and 12).

Frappe v15 has no hook for "a new device logged in", so the `on_login` hook compares a hash of the device with the
devices this login used before. The hash is kept as an Info Comment on the User: Frappe's Activity Log holds the IP
but not the user agent, and a Comment needs no new doctype. A browser update must not look like a new device, so the
hash is of the device and browser family, never the version. A new IP alone sends nothing, because a phone changes
IP all day. The first login ever, and the first one after this feature arrives, only remember the device."""

import hashlib
import re

import frappe
from frappe import _
from frappe.utils import format_datetime, get_datetime, now_datetime

from portal.services import message_blocks, message_whatsapp

DEVICE_PREFIX = "Known device: "
# The first match wins, so a phone is not read as the desktop system it pretends to be
OPERATING_SYSTEMS = (
	("iPhone", r"iPhone"),
	("iPad", r"iPad"),
	("Android phone", r"Android"),
	("Windows computer", r"Windows"),
	("Mac", r"Macintosh|Mac OS X"),
	("Linux computer", r"Linux|X11"),
)
BROWSERS = (
	("Edge", r"Edg(e|A|iOS)?/"),
	("Opera", r"OPR/|Opera"),
	("Firefox", r"Firefox/|FxiOS/"),
	("Chrome", r"Chrome/|CriOS/"),
	("Safari", r"Safari/"),
)


def get_device_label(user_agent: str | None) -> str:
	"""'iPhone, Safari': the family of the device and the browser, which is all the customer needs to recognise."""
	agent = user_agent or ""
	system = next((label for label, pattern in OPERATING_SYSTEMS if re.search(pattern, agent)), "")
	browser = next((label for label, pattern in BROWSERS if re.search(pattern, agent)), "")
	return ", ".join(part for part in (system, browser) if part) or "an unknown device"


def get_device_hash(user_agent: str | None) -> str:
	return hashlib.sha256(get_device_label(user_agent).encode()).hexdigest()


def is_customer_login(user: str) -> bool:
	"""Only a portal customer. Staff, the Administrator and Guest never get these messages."""
	if user in ("Guest", "Administrator"):
		return False
	if frappe.db.get_value("User", user, "user_type") != "Website User":
		return False
	return "Customer" in frappe.get_roles(user)


def is_known_device(user: str, device_hash: str) -> bool:
	return bool(
		frappe.db.exists(
			"Comment",
			{
				"comment_type": "Info",
				"reference_doctype": "User",
				"reference_name": user,
				"content": DEVICE_PREFIX + device_hash,
			},
		)
	)


def has_any_known_device(user: str) -> bool:
	return bool(
		frappe.db.exists(
			"Comment",
			{
				"comment_type": "Info",
				"reference_doctype": "User",
				"reference_name": user,
				"content": ["like", DEVICE_PREFIX + "%"],
			},
		)
	)


def remember_device(user: str, device_hash: str) -> None:
	frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": "User",
			"reference_name": user,
			"content": DEVICE_PREFIX + device_hash,
		}
	).insert(ignore_permissions=True)


def check_new_device(login_manager=None) -> None:
	"""Hook `on_login`. Never blocks a login: a failure is logged and the customer carries on."""
	try:
		user = login_manager.user if login_manager else frappe.session.user
		if is_customer_login(user):
			notify_if_new_device(user, frappe.get_request_header("User-Agent"))
	except Exception:
		# No user, IP or device in the log: they are personal data
		frappe.log_error(title="New device check failed", message=frappe.get_traceback())


def notify_if_new_device(user: str, user_agent: str | None) -> bool:
	"""Remembers the device. True when the customer was told of a new one."""
	device_hash = get_device_hash(user_agent)
	if is_known_device(user, device_hash):
		return False
	was_first = not has_any_known_device(user)
	remember_device(user, device_hash)
	if was_first:
		return False
	send_new_login(user, get_device_label(user_agent))
	return True


def get_time_text(when=None) -> str:
	return format_datetime(get_datetime(when or now_datetime()), "EEEE d MMMM, HH:mm")


def send_new_login(user: str, device_label: str) -> None:
	"""The "New Login" Notification (email), and its WhatsApp copy, which is a dry run until the owner turns it on."""
	document = frappe.get_doc("User", user)
	# The Notification's words read these two: the device and the time, never an IP address
	document.portal_device = device_label
	document.portal_login_time = get_time_text()
	document.run_method("portal_new_login")
	text = _("It was on {0}, on {1}.").format(document.portal_device, document.portal_login_time)
	send_security_whatsapp(user, "New Login", text)


def send_security_whatsapp(user: str, kind: str, text: str) -> None:
	"""The template says what to do, so the log's text only says when; its button opens the password reset."""
	link = message_blocks.get_portal_link("/login?forgot=1")
	message_whatsapp.send_to_user(kind, user, text, link, ("User", user))


@frappe.whitelist(allow_guest=True)
def update_password(
	new_password: str, logout_all_sessions: int = 0, key: str | None = None, old_password: str | None = None
):
	"""Frappe's reset and change, then the "Password Changed" email. Used through `override_whitelisted_methods`.

	The email never blocks the change: the password is already saved when it is sent."""
	from frappe.core.doctype.user.user import update_password as frappe_update_password

	result = frappe_update_password(new_password, logout_all_sessions, key, old_password)
	if frappe.local.response.get("http_status_code") != 410:
		notify_password_changed(frappe.session.user)
	return result


def notify_password_changed(user: str) -> None:
	try:
		if is_customer_login(user):
			frappe.get_doc("User", user).run_method("portal_password_changed")
			send_security_whatsapp(user, "Password Changed", _("This was on {0}.").format(get_time_text()))
	except Exception:
		frappe.log_error(title="Password changed email failed", message=frappe.get_traceback())
