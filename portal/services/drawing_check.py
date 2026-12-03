"""Ask staff to check a new drawing (spec 028 Decision 13): a price for a person depends on a verified drawing."""

import frappe
from frappe import _

SETTINGS = "Evergro Portal Settings"
PREFIX = "Check the drawing of "


def ask_to_check(address, method=None) -> None:
	"""Address on_update: a changed, unverified drawing of a property we can price gets one open ToDo for the agent."""
	if address.custom_lawn_verified:
		close_checks(address.name)
		return
	if not address.get("custom_lawn_shapes") or not address.has_value_changed("custom_lawn_shapes"):
		return
	if not is_priceable(address) or has_open_check(address.name):
		return
	agent = frappe.db.get_single_value(SETTINGS, "quote_follow_up_agent")
	if not agent:
		frappe.log_error(
			"Drawing check has no agent",
			_(
				"Address {0} needs its drawing checked. Set Quote follow-up agent in Evergro Portal Settings."
			).format(address.name),
		)
		return
	frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": agent,
			"reference_type": "Address",
			"reference_name": address.name,
			"description": PREFIX + address.name,
			"assigned_by": "Administrator",
		}
	).insert(ignore_permissions=True)


def is_priceable(address) -> bool:
	"""A customer's property, or a lead's inside a zone. A waitlisted pin has no price to give (decisions #65)."""
	doctypes = {link.link_doctype for link in address.links}
	return "Customer" in doctypes or bool(address.get("custom_route_zone"))


def has_open_check(address: str) -> bool:
	return bool(
		frappe.db.exists(
			"ToDo",
			{
				"reference_type": "Address",
				"reference_name": address,
				"status": "Open",
				"description": ["like", f"{PREFIX}%"],
			},
		)
	)


def close_checks(address: str) -> None:
	for todo in frappe.get_all(
		"ToDo",
		filters={
			"reference_type": "Address",
			"reference_name": address,
			"status": "Open",
			"description": ["like", f"{PREFIX}%"],
		},
		pluck="name",
	):
		frappe.db.set_value("ToDo", todo, "status", "Closed")
