import re

import frappe

# The slogan band that closed the old designs. The shell's own footer now follows it, so the email ended twice
BAND = re.compile(r"[ \t]*<tr\b[^>]*>(?:(?!<tr\b).)*?Your lawn, Our Passion.*?</tr>\s*?\n?", re.DOTALL)
RECORDS = (("Email Template", "response_html"), ("Email Template", "response"), ("Notification", "message"))


def execute():
	"""One footer under every email (spec 068). Only the band goes, the words stay. Safe to run twice."""
	for doctype, field in RECORDS:
		for name in frappe.get_all(
			doctype, filters={field: ("like", "%Your lawn, Our Passion%")}, pluck="name", order_by="name"
		):
			text = frappe.db.get_value(doctype, name, field)
			frappe.db.set_value(doctype, name, field, BAND.sub("", text))
