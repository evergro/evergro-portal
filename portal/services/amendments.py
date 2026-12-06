"""The newest version of a document that was cancelled and amended (spec 053).

An invoice or order is changed by cancelling it and amending it: `ACC-SINV-2026-00262` becomes `-1`, then `-2`. A link or
a notification that holds an old name shows the newest submitted version of it."""

import frappe

from portal.services.customer import assert_owns


def get_root(doctype: str, name: str) -> str:
	"""The original document of the chain, walking `amended_from` up."""
	seen = {name}
	while parent := frappe.db.get_value(doctype, name, "amended_from"):
		if parent in seen:
			break
		seen.add(parent)
		name = parent
	return name


def get_latest_version(doctype: str, name: str) -> str:
	"""The newest submitted document in the chain of `name`, else `name` itself.

	Only a row that points back through `amended_from` belongs to the chain, never a similar name. The newest is the one
	furthest down the chain, so a cancelled tip gives way to the newest version still submitted, also when `name` is the
	cancelled tip. A draft is work in progress that the customer was not sent, so it is skipped."""
	root = get_root(doctype, name)
	latest = root if frappe.db.get_value(doctype, root, "docstatus") == 1 else None
	frontier = [root]
	while frontier:
		rows = frappe.get_all(
			doctype,
			filters={"amended_from": ["in", frontier]},
			fields=["name", "docstatus"],
			order_by="creation asc",
		)
		latest = next((row.name for row in reversed(rows) if row.docstatus == 1), latest)
		frontier = [row.name for row in rows]
	return latest or name


def get_owned_latest_version(doctype: str, name: str, customer: str, customer_field: str = "customer") -> str:
	"""The newest version of a document the customer owns. Both the name given and the newest must be theirs, and a
	name that is not looks the same as one that does not exist."""
	assert_owns(doctype, name, customer, customer_field)
	latest = get_latest_version(doctype, name)
	if latest != name:
		assert_owns(doctype, latest, customer, customer_field)
	return latest
