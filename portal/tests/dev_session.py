"""A login session for a test user on a `.local` site, without a password. Never for production.

Run: bench --site evergro.local execute portal.tests.dev_session.make_session --kwargs '{"user": "someone@example.com"}'
The last line printed is the session id. Set it as the `sid` cookie. Remove it with `delete_session`."""

import frappe
from frappe.auth import CookieManager
from frappe.sessions import Session
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request


def _refuse_outside_dev() -> None:
	if not frappe.local.site.endswith(".local"):
		frappe.throw("Test sessions are only for .local sites.")


def make_session(user: str) -> str:
	_refuse_outside_dev()
	frappe.local.request = Request(EnvironBuilder().get_environ())
	frappe.local.request_ip = "127.0.0.1"
	frappe.local.cookie_manager = CookieManager()
	user_type = frappe.db.get_value("User", user, "user_type")
	session = Session(user, resume=False, full_name="", user_type=user_type)
	frappe.db.commit()
	print(session.sid)
	return session.sid


def delete_session(user: str) -> None:
	_refuse_outside_dev()
	frappe.db.delete("Sessions", {"user": user})
	frappe.db.commit()
