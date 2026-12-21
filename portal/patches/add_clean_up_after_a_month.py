import frappe

from portal.services.offer_questions import get_rows


def execute() -> None:
	"""A lawn not cut for a month gets the clean-up too (owner, 2026-12-21). Only the seeded answer staff never edited
	is changed: no effect and the seeded reply. Safe to run twice."""
	seeded = next(
		row for row in get_rows() if (row["question_key"], row["answer_key"]) == ("lastcut", "month")
	)
	for name in frappe.get_all(
		"Campaign Question",
		filters={
			"parenttype": "Campaign",
			"question_key": "lastcut",
			"answer_key": "month",
			"effect": ["in", ["Nothing", ""]],
			"answer_reply": "Not too far gone.",
		},
		pluck="name",
	):
		values = {
			"effect": seeded["effect"],
			"effect_value": seeded["effect_value"],
			"answer_reply": seeded["answer_reply"],
			"reason": seeded["reason"],
		}
		frappe.db.set_value("Campaign Question", name, values)
