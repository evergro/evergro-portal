"""Move the shipped Notifications and Email Templates to the voice of spec 066 without undoing staff edits.

A record is rewritten only when its subject and body still equal the text this app shipped before (kept in
`voice_originals.json`). A record staff changed is left alone, and a missing one is made by `shipped_records`.
Safe to run twice: after the first run a record no longer equals the old text."""

import json

import frappe

from portal.services import shipped_records

ORIGINALS = "voice_originals.json"
BODY_FIELDS = {"Notification": "message", "Email Template": "response_html"}
REMOVED = (("Notification", "Plan Cancelled"),)


def get_originals() -> dict:
	with open(frappe.get_app_path("portal", "patches", ORIGINALS)) as handle:
		return json.load(handle)


def is_unedited(doctype: str, name: str, original: dict) -> bool:
	field = BODY_FIELDS[doctype]
	current = frappe.db.get_value(doctype, name, ["subject", field], as_dict=True)
	return bool(current) and current.subject == original["subject"] and current[field] == original[field]


def execute():
	originals = get_originals()
	for file in shipped_records.FILES:
		for row in shipped_records.get_rows(file):
			doctype, name = row["doctype"], row["name"]
			original = originals[doctype].get(name)
			if original and is_unedited(doctype, name, original):
				field = BODY_FIELDS[doctype]
				frappe.db.set_value(doctype, name, {"subject": row["subject"], field: row[field]})
	for doctype, name in REMOVED:
		original = originals[doctype].get(name)
		if original and frappe.db.exists(doctype, name) and is_unedited(doctype, name, original):
			frappe.delete_doc(doctype, name, ignore_permissions=True, force=True)
