"""The one address a WhatsApp button needs when its link is on another site (spec 068)."""

import frappe
from frappe.utils.verified_command import verify_request


@frappe.whitelist(allow_guest=True)
def open_link(to: str) -> None:
	"""Redirects to `to` only when this site signed the address itself, so it is no open redirect."""
	if not verify_request():
		return
	frappe.local.response["type"] = "redirect"
	frappe.local.response["location"] = to
