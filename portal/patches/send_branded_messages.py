"""Give the shipped emails the wording and blocks of spec 068, without undoing staff edits.

A record is rewritten only when its subject and body still equal a text this app shipped: the first one
(`voice_originals.json`), spec 066's (`branded_originals.json`) or an older one a site may still hold
(`earlier_originals.json`). Only those two fields change, so a switch staff set stays. A missing record is made by
`shipped_records`. Safe to run twice."""

import json

import frappe

from portal.patches import rewrite_messages_in_one_voice as voice
from portal.services import shipped_records

ORIGINALS = ("voice_originals.json", "branded_originals.json", "earlier_originals.json")


def get_shipped_versions() -> dict[tuple[str, str], list[dict]]:
	"""Every text shipped before, for each (doctype, name)."""
	versions = {}
	for file in ORIGINALS:
		with open(frappe.get_app_path("portal", "patches", file)) as handle:
			for doctype, records in json.load(handle).items():
				for name, shipped in records.items():
					texts = shipped if isinstance(shipped, list) else [shipped]
					versions.setdefault((doctype, name), []).extend(texts)
	return versions


def execute():
	versions = get_shipped_versions()
	for file in shipped_records.FILES:
		for row in shipped_records.get_rows(file):
			doctype, name = row["doctype"], row["name"]
			field = voice.BODY_FIELDS[doctype]
			if any(
				voice.is_unedited(doctype, name, original) for original in versions.get((doctype, name), [])
			):
				frappe.db.set_value(doctype, name, {"subject": row["subject"], field: row[field]})
