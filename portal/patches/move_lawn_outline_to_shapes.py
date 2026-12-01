import json

import frappe
from frappe.utils.fixtures import sync_fixtures

OLD_FIELD = "Address-custom_lawn_outline"


def execute():
	"""Each lawn outline becomes one grass shape (spec 019, phase 4), then the old field goes. Safe to run twice:
	an address that already has shapes is left alone, and without the old column there is nothing to move."""
	# Fixtures sync after patches, so the new field is made here first
	sync_fixtures("portal")
	if frappe.db.has_column("Address", "custom_lawn_outline"):
		for address in frappe.get_all(
			"Address",
			filters={"custom_lawn_outline": ("is", "set")},
			fields=["name", "custom_lawn_outline", "custom_lawn_shapes"],
		):
			move_outline(address)
	if frappe.db.exists("Custom Field", OLD_FIELD):
		frappe.delete_doc("Custom Field", OLD_FIELD, ignore_permissions=True)


def move_outline(address) -> None:
	if address.custom_lawn_shapes:
		return
	outline = json.loads(address.custom_lawn_outline or "[]")
	if len(outline) < 3:
		return
	shapes = [{"type": "grass", "path": [{"lat": point["lat"], "lng": point["lng"]} for point in outline]}]
	frappe.db.set_value(
		"Address", address.name, "custom_lawn_shapes", json.dumps(shapes), update_modified=False
	)
