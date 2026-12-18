from portal.patches.remove_records import delete_settings


def execute():
	"""The rain catch-up and the September time budget are gone (spec 061, 2026-12-18)."""
	delete_settings(["catch_up_round_count", "catch_up_extra_minutes_per_stop", "catch_up_extra_crew_hours"])
