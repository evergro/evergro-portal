"""Robots rules that no longer block /login, so a crawler can read its noindex header (spec 058). Only the rules the first
version of the website patch wrote are replaced; rules an owner edited stay."""

import frappe

from portal.patches.set_up_public_website import ROBOTS

FIRST_VERSION = """User-agent: *
Disallow: /app
Disallow: /api/
Disallow: /portal
Disallow: /login
Disallow: /quote/
Disallow: /refer/
Disallow: /pay
"""


def execute():
	if frappe.db.get_single_value("Website Settings", "robots_txt") == FIRST_VERSION:
		frappe.db.set_single_value("Website Settings", "robots_txt", ROBOTS)
