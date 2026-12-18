from portal.patches.remove_records import delete_settings


def execute():
	"""Settings that became code constants or went with a removed feature (spec 061, 2026-12-18)."""
	delete_settings(
		["pause_maximum_share_percent", "pause_minimum_months", "resume_link_days", "review_ask_days"]
	)
