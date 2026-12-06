"""Robots rules that block only /api/ (spec 059). Only the rules the first two versions of the website patch wrote are
replaced; rules an owner edited stay. Safe to run twice."""

import frappe

from portal.patches.set_up_public_website import ROBOTS

SECOND_VERSION = """User-agent: *
Disallow: /app
Disallow: /api/
Disallow: /portal
Disallow: /quote/
Disallow: /refer/
Disallow: /pay
"""


def execute():
	if frappe.db.get_single_value("Website Settings", "robots_txt") == SECOND_VERSION:
		frappe.db.set_single_value("Website Settings", "robots_txt", ROBOTS)
