"""The before and after photos of an Item (spec 055): one reader for every feature that shows them.

Only public files are returned. A guest holding a quote link cannot open a private file, and a private file is never
made public here, so an Item whose photos are private shows no pair."""

import frappe

PUBLIC_FILE_PREFIX = "/files/"


def get_before_after(item_code: str | None) -> dict | None:
	"""{before, after, caption} when the Item has both public photos, else None."""
	if not item_code:
		return None
	before, after, caption = frappe.db.get_value(
		"Item",
		item_code,
		["custom_before_image", "custom_after_image", "custom_before_after_caption"],
	) or (None, None, None)
	if not (is_public(before) and is_public(after)):
		return None
	return {"before": before, "after": after, "caption": (caption or "").strip()}


def is_public(file_url: str | None) -> bool:
	return bool(file_url) and file_url.startswith(PUBLIC_FILE_PREFIX)
