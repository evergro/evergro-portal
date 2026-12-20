"""Where waiting people live, and telling the office when a zone covers them (spec 027 Phase 3)."""

import json
from urllib.parse import quote

import frappe
from frappe import _
from frappe.utils import cint, escape_html, flt, get_url_to_form

from portal.services import offer_pricing, quote_follow_up, route_zones
from portal.services.offer_property import LEAD, WAITLIST

SETTINGS = "Evergro Portal Settings"
ESTIMATE_FREQUENCY = "Weekly"


def get_waiting_properties(status: str | None = WAITLIST, from_date: str | None = None) -> list[dict]:
	"""Every Address linked to a CRM Lead, with the lead, for leads in the status (all statuses when empty)."""
	address, link, lead = (
		frappe.qb.DocType("Address"),
		frappe.qb.DocType("Dynamic Link"),
		frappe.qb.DocType(LEAD),
	)
	query = (
		frappe.qb.from_(address)
		.join(link)
		.on((link.parent == address.name) & (link.parenttype == "Address") & (link.link_doctype == LEAD))
		.join(lead)
		.on(lead.name == link.link_name)
		.select(
			address.name.as_("address"),
			address.pincode,
			address.address_line2.as_("suburb"),
			address.custom_latitude.as_("latitude"),
			address.custom_longitude.as_("longitude"),
			address.custom_lawn_area.as_("lawn"),
			address.custom_paving_area.as_("paving"),
			address.custom_beds_area.as_("beds"),
			address.modified,
			lead.name.as_("lead"),
		)
	)
	if status:
		query = query.where(lead.status == status)
	if from_date:
		query = query.where(address.modified >= from_date)
	return query.run(as_dict=True)


def get_area_rows(status: str | None = WAITLIST, from_date: str | None = None) -> list[dict]:
	"""One row for each postal code and suburb: how many leads, how much lawn, the newest request and an estimate."""
	rows: dict[tuple, dict] = {}
	for place in get_waiting_properties(status, from_date):
		key = (place.pincode or "", (place.suburb or "").strip().title())
		row = rows.setdefault(
			key,
			{"postal_code": key[0], "suburb": key[1], "leads": set(), "lawn": 0, "newest": None, "value": 0},
		)
		row["leads"].add(place.lead)
		row["lawn"] += flt(place.lawn)
		row["newest"] = max(filter(None, (row["newest"], place.modified)))
		row["value"] += get_monthly_estimate(place)
	return [
		{**row, "leads": len(row["leads"]), "lawn": round(row["lawn"]), "lead_names": sorted(row["leads"])}
		for row in sorted(rows.values(), key=lambda row: (-len(row["leads"]), row["postal_code"]))
	]


def get_monthly_estimate(place) -> float:
	"""Today's price of the cheapest package every week, for the areas drawn. A lawn we quote by hand counts 0."""
	if flt(place.lawn) <= 0:
		return 0
	areas = {"Lawn": flt(place.lawn), "Paving": flt(place.paving), "Garden beds": flt(place.beds)}
	packages = offer_pricing.get_packages(areas, ESTIMATE_FREQUENCY)
	return flt(packages[0]["perMonth"]) if packages else 0


def get_leads_link(leads: list[str]) -> str:
	return "/app/crm-lead?name=" + quote(json.dumps(["in", leads]))


def get_waiting_inside(boundary: list[dict]) -> list[str]:
	"""The Waitlist leads with a property pin inside the boundary."""
	return sorted(
		{
			place.lead
			for place in get_waiting_properties()
			if place.latitude
			and place.longitude
			and route_zones.is_inside({"lat": flt(place.latitude), "lng": flt(place.longitude)}, boundary)
		}
	)


def alert_zone(zone) -> None:
	"""Route Zone on_update: a new zone, a new boundary or a zone switched on that covers waiting people gives the
	follow-up agent one ToDo. It never changes a lead or sends a message (spec 027 Decision 11)."""
	if not zone.is_active or not zone.boundary or not has_coverage_changed(zone):
		return
	leads = get_waiting_inside(json.loads(zone.boundary))
	if not leads:
		return
	agent = quote_follow_up.get_active_user(frappe.db.get_single_value(SETTINGS, "quote_follow_up_agent"))
	if not agent:
		frappe.log_error(
			"Waitlist in a zone has no agent",
			_(
				"{0} waiting people are inside {1}. Set Quote follow-up agent in Evergro Portal Settings."
			).format(len(leads), zone.name),
		)
		return
	add_todo(zone, leads, agent)


def has_coverage_changed(zone) -> bool:
	before = zone.get_doc_before_save()
	if not before or not before.is_active or not before.boundary:
		return True
	return json.loads(before.boundary) != json.loads(zone.boundary)


def add_todo(zone, leads: list[str], agent: str) -> None:
	if len(leads) == 1:
		text = _("1 person on the waitlist is inside {0}.").format(zone.name)
	else:
		text = _("{0} people on the waitlist are inside {1}.").format(len(leads), zone.name)
	link = f'<a href="{get_leads_link(leads)}">{escape_html(_("Open the leads"))}</a>'
	zone_link = f'<a href="{get_url_to_form("Route Zone", zone.name)}">{escape_html(_("Open the zone"))}</a>'
	steps = escape_html(_("On the zone, press Send area-open messages, read the list and approve it."))
	frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": agent,
			"reference_type": "Route Zone",
			"reference_name": zone.name,
			"description": f"<p>{escape_html(text)}</p><p>{steps}</p><p>{zone_link} | {link}</p>",
		}
	).insert(ignore_permissions=True)


def get_neighbour_progress(lead: str) -> dict:
	"""How many waiting households share the lead's suburb, and the number that opens an area (a setting).

	Every waitlisted lead consented when it joined, because the request is refused without the tick."""
	needed = cint(frappe.db.get_single_value(SETTINGS, "waitlist_demand_threshold"))
	row = next((row for row in get_area_rows() if lead in row["lead_names"]), None)
	return {"count": row["leads"] if row else 1, "needed": needed, "suburb": row["suburb"] if row else ""}
