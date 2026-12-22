"""Spec 064 Phase 3: a new field on a Single gets no default, so the two day settings are filled here. The switch stays
off. Safe to run twice: a value already stored, 0 included, is kept."""

import frappe

SETTINGS = "Evergro Portal Settings"
DAYS = {"sign_up_reminder_days": 1, "sign_up_cancel_days": 3}


def execute() -> None:
	stored = frappe.db.get_singles_dict(SETTINGS)
	for field, days in DAYS.items():
		if stored.get(field) is None:
			frappe.db.set_single_value(SETTINGS, field, days)
