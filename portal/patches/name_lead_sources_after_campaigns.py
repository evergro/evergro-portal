"""Leads from an offer page name their Campaign as the source (spec 062). A lead whose campaign cannot be found, from
its Campaign field or the "Offer: <page address>" note, keeps the source "Offer page"."""

import re

import frappe

from portal.services import offers

OLD_SOURCE = "Offer page"


def get_campaign(lead: str) -> str | None:
	campaign = frappe.db.get_value("Lead", lead, "campaign_name")
	if campaign:
		return campaign
	notes = frappe.get_all(
		"CRM Note",
		filters={"parent": lead, "parenttype": "Lead"},
		pluck="note",
		order_by="idx desc",
	)
	for note in notes:
		match = re.search(r"Offer: ([\w-]+)", note)
		campaign = offers.find_campaign_name(match.group(1)) if match else None
		if campaign:
			return campaign
	return None


def execute():
	left = []
	for lead in frappe.get_all("Lead", filters={"source": OLD_SOURCE}, pluck="name", order_by="creation asc"):
		campaign = get_campaign(lead)
		if not campaign:
			left.append(lead)
			continue
		if not frappe.db.exists("Lead Source", campaign):
			frappe.get_doc({"doctype": "Lead Source", "source_name": campaign}).insert(
				ignore_permissions=True
			)
		frappe.db.set_value(
			"Lead", lead, {"source": campaign, "campaign_name": campaign}, update_modified=False
		)
	if left:
		print(f"Leads left on source {OLD_SOURCE} (no campaign found): {', '.join(left)}")
