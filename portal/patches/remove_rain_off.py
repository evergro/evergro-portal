from portal.patches.remove_records import delete_records


def execute():
	"""Rain-off is gone: staff reschedule a visit with a reason instead (spec 061, 2026-12-18)."""
	delete_records("Notification", ["Visit Rain Delay"])
	delete_records("Notification Type", ["Visit Rain Delay"])
