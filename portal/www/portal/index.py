import json
import os

import frappe
from frappe import _

from portal.services import offers
from portal.website import offer_page

no_cache = 1


def get_boot() -> dict:
	"""The socket.io room is the site's (spec 049 Decision 5). Behind a proxy it is the page's own origin; Frappe's
	development server runs it on its own port, as Desk's `get_host` does."""
	boot = {"csrf_token": frappe.sessions.get_csrf_token(), "sitename": frappe.local.site}
	if frappe.conf.developer_mode:
		boot["socketio_port"] = frappe.conf.socketio_port or 9000
	return boot


def get_context(context):
	path = frappe.local.request.path
	if path.startswith("/portal") and frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = f"/login?redirect-to={path}"
		raise frappe.Redirect

	redirect_to_standard_offer(path)
	context.update(offer_page.get_context(path))
	context.boot = get_boot()
	context.js_file, context.css_files = get_built_files()


def redirect_to_standard_offer(path: str) -> None:
	"""An offer address that is not running goes to the standard page, the same as the browser does (spec 025)."""
	parts = path.strip("/").split("/")
	if len(parts) < 2 or parts[0] != "offer" or parts[1] == offers.STANDARD_SLUG:
		return
	if not offers.is_live_page(parts[1]):
		frappe.local.flags.redirect_location = "/".join(["", "offer", offers.STANDARD_SLUG, *parts[2:]])
		raise frappe.Redirect


def get_built_files():
	manifest_path = frappe.get_app_path("portal", "public", "portal", ".vite", "manifest.json")
	if not os.path.exists(manifest_path):
		return None, []
	with open(manifest_path) as manifest_file:
		entry = json.load(manifest_file).get("index.html", {})
	return entry.get("file"), entry.get("css", [])


@frappe.whitelist(allow_guest=True)
def get_context_for_dev():
	# Guests may call it because promo pages need no login. It exposes nothing a built page does not.
	if not frappe.conf.developer_mode:
		frappe.throw(_("This is for development only."))
	return get_boot()
