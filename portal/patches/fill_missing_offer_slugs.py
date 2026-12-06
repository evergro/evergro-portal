"""Every Campaign gets its page address (spec 059). The validate hook sets one on save, but a Campaign made before the
hook, or by a direct database write, has none. Only empty slugs are filled, so a second run changes nothing."""

import frappe

from portal.services import offers


def execute():
	for name in frappe.get_all("Campaign", filters={"custom_slug": ["in", ["", None]]}, pluck="name"):
		frappe.db.set_value("Campaign", name, "custom_slug", offers.generate_slug())
