from portal.services import package_update


def execute():
	"""Pavement weed control and hedge trim leave the offer (spec 060): the answers that added them stop doing so. The Items
	stay as they are, because existing subscriptions bill them. Safe to run twice."""
	package_update.fix_question_effects()
	package_update.fix_question_wording()
