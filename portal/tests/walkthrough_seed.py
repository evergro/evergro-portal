"""The starting point of the end-to-end walk-through (spec 040). Dev sites only, never production.

Run: bench --site evergro.local execute portal.tests.walkthrough_seed.seed
Safe to run again: it makes what is missing and changes nothing else. Other dev records stay (owner, 2026-11-30).
"""

import frappe

STAFF_EMAIL = "walkthrough-staff@example.com"
# Accounts Manager starts a subscription from a quote and makes its visits now (spec 028)
STAFF_ROLES = ("Sales Manager", "Sales User", "Accounts Manager")

# Items an early offer seed made and later renamed or dropped (decisions of 2026-12-02). They are
# disabled, not deleted: old quotes or plans on a dev site may still link to them.
LEFTOVER_OFFER_ITEMS = (
	"SVC-POOP",
	"SVC-POOL",
	"SVC-CLEANUP",
	"SVC-WEED-PAVE",
	"SVC-FERT-LAWN",
	"BEN-WEED-WINTER",
	"BEN-FERT-SPRING",
	"BEN-PRIVILEGE",
	"BEN-FIFTH-WEEK",
)


def seed() -> None:
	disable_leftover_offer_items()
	make_staff_user()
	frappe.db.commit()
	print(f"Walk-through staff: {STAFF_EMAIL} (log in with a session, see the browser-check memory note)")


def disable_leftover_offer_items() -> list[str]:
	"""Disables the leftovers that are still enabled, and returns their codes."""
	codes = frappe.get_all(
		"Item", filters={"name": ("in", LEFTOVER_OFFER_ITEMS), "disabled": 0}, pluck="name"
	)
	for code in codes:
		frappe.db.set_value("Item", code, "disabled", 1)
	return codes


def make_staff_user() -> str:
	"""A Desk user for the employee journey. No password is set: the walk-through logs in with a session."""
	if not frappe.db.exists("User", STAFF_EMAIL):
		frappe.get_doc(
			{
				"doctype": "User",
				"email": STAFF_EMAIL,
				"first_name": "Walkthrough",
				"last_name": "Staff",
				"user_type": "System User",
				"send_welcome_email": 0,
			}
		).insert(ignore_permissions=True)
	user = frappe.get_doc("User", STAFF_EMAIL)
	missing = [role for role in STAFF_ROLES if role not in {row.role for row in user.roles}]
	if missing:
		user.add_roles(*missing)
	return STAFF_EMAIL


def start_session(user: str = STAFF_EMAIL) -> str:
	"""A logged-in session for a passwordless walk-through user, and its sid for the browser's `sid` cookie.
	Only the walk-through staff and e2e logins are allowed, so this can never open a real customer's account."""
	if user != STAFF_EMAIL and not user.endswith("@example.com"):
		frappe.throw(f"start_session is for walk-through users only, not {user}.")
	from frappe.auth import CookieManager
	from frappe.sessions import Session
	from werkzeug.test import EnvironBuilder
	from werkzeug.wrappers import Request

	frappe.local.request = Request(EnvironBuilder().get_environ())
	frappe.local.request_ip = "127.0.0.1"
	frappe.local.cookie_manager = CookieManager()
	user_type = frappe.db.get_value("User", user, "user_type")
	session = Session(user, resume=False, full_name="", user_type=user_type)
	frappe.db.commit()
	return session.sid


def end_sessions(user: str = STAFF_EMAIL) -> None:
	frappe.db.sql("delete from tabSessions where user = %s", user)
	frappe.db.commit()
