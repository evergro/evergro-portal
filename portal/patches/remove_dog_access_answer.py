import frappe

# The answer as the seed wrote it (spec 026). The owner removed it on 2026-12-03 (spec 041)
QUESTION, ANSWER, LABEL = "access", "yarddog", "There's a dog in the yard"
SEEDED_ACCESS_ANSWERS = {"open", "code", "home", ANSWER}


def execute():
	"""Removes the seeded dog answer from every campaign whose access question staff never edited. Safe twice."""
	campaigns = frappe.get_all(
		"Campaign Question",
		filters={
			"parenttype": "Campaign",
			"question_key": QUESTION,
			"answer_key": ANSWER,
			"answer_label": LABEL,
		},
		pluck="parent",
		distinct=True,
	)
	for name in campaigns:
		remove_answer(frappe.get_doc("Campaign", name))


def remove_answer(campaign) -> None:
	access = {row.answer_key for row in campaign.custom_questions if row.question_key == QUESTION}
	needed = any(deal.requires_answer == f"{QUESTION}:{ANSWER}" for deal in campaign.custom_deals)
	if access != SEEDED_ACCESS_ANSWERS or needed:
		return
	campaign.custom_questions = [
		row
		for row in campaign.custom_questions
		if not (row.question_key == QUESTION and row.answer_key == ANSWER)
	]
	campaign.save(ignore_permissions=True)
