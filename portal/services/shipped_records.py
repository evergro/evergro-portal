"""The Notifications and Email Templates the app ships (spec 061; owner, 2026-12-21).

They are not fixtures: Frappe imports a fixture over the site's record on every migrate, which would undo the words and
the switch staff chose. A record is made when it is missing and never written over."""

import json

import frappe

FILES = ("email_template.json", "notification.json")


def get_rows(file: str) -> list[dict]:
	with open(frappe.get_app_path("portal", "records", file)) as handle:
		return json.load(handle)


def make_missing_records() -> None:
	"""after_migrate and after_sync (a new install). Safe to run twice."""
	for file in FILES:
		for row in get_rows(file):
			if frappe.db.exists(row["doctype"], row["name"]):
				continue
			values = {key: value for key, value in row.items() if key != "modified"}
			frappe.get_doc(values).insert(ignore_permissions=True, set_name=row["name"])
