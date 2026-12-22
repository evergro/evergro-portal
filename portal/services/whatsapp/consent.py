"""Who may get a promotion by WhatsApp. STOP is handled by `evergro_whatsapp` alone, so without it a stop line would be
an empty promise and no marketing message is sent."""

import frappe

HUB = "evergro_whatsapp"


def has_stop_handling() -> bool:
	return HUB in frappe.get_installed_apps()


def has_opted_out(phone: str) -> bool:
	from evergro_whatsapp.chats.optout import has_promotions_off

	return has_promotions_off(phone)


def is_marketing_allowed(phone: str) -> bool:
	return has_stop_handling() and not has_opted_out(phone)


def is_stop_or_start(text: str | None) -> bool:
	"""The hub's own words for stopping and starting promotions; it answers those itself."""
	if not has_stop_handling():
		return (text or "").strip().lower() in ("stop", "start")
	from evergro_whatsapp.chats.optout import get_command

	return bool(get_command(text))
