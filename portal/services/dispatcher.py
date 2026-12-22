"""The Dispatcher (spec 072): the office person who owns the visits. The role is a fixture; Service Visit and Route
Zone name it in their own permissions."""

import frappe
from frappe.permissions import add_permission, update_permission_property

ROLE = "Dispatcher"
# What opening a visit needs. Employee and Item hold more than a Dispatcher needs, so they can only be picked
READS = {"Customer": "read", "Address": "read", "Employee": "select", "Item": "select"}


def set_up_permissions() -> None:
	"""after_migrate and after a fresh install. A rule staff changed in the Role Permissions Manager stays."""
	for doctype, ptype in READS.items():
		filters = {"parent": doctype, "role": ROLE, "permlevel": 0}
		if frappe.db.exists("Custom DocPerm", filters):
			continue
		add_permission(doctype, ROLE, ptype=ptype)
		if ptype != "read":
			# add_permission always gives read as well
			update_permission_property(doctype, ROLE, 0, "read", 0)
		frappe.clear_cache(doctype=doctype)
