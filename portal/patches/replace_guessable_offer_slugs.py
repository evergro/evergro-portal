import frappe

from portal.services import offers

GUESSABLE = ("spring-special",)


def execute():
	"""An offer's page address is a long random token (spec 025). The seeded guessable ones are replaced once;
	a campaign that already has a token is left alone, so the patch is safe to run twice."""
	for slug in GUESSABLE:
		name = frappe.db.get_value("Campaign", {"custom_slug": slug}, "name")
		if name:
			frappe.db.set_value("Campaign", name, "custom_slug", offers.generate_slug())
