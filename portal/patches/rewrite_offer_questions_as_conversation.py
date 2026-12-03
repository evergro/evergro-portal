import frappe

from portal.services import offer_catalogue, offer_questions, offers


def execute():
	"""The offer questions as a conversation (spec 026). Safe to run twice: only an untouched seeded set is rewritten."""
	# The effect left the options; a row still holding it would stop staff saving its Campaign
	frappe.db.sql(
		"""update `tabCampaign Question` set effect = 'Nothing', effect_value = ''
		where effect = 'Ask to measure'"""
	)
	offer_questions.seed_questions(offer_catalogue.SPRING_NAME, offer_catalogue.SPRING_DEALS)
	offer_questions.seed_questions(offers.STANDARD_NAME, [])
