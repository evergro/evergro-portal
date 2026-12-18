from portal.patches.remove_records import delete_records


def execute():
	"""The "also tell this person" contact is gone (spec 061, 2026-12-18)."""
	delete_records(
		"Custom Field",
		[f"Subscription-custom_also_notify_{name}" for name in ("name", "phone", "agreed")],
	)
