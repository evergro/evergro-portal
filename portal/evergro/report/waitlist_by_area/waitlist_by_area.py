import frappe
from frappe import _
from frappe.utils import escape_html

from portal.services import waitlist


def execute(filters: dict | None = None):
	"""Where the people who wait for us live (spec 027 Decision 10)."""
	frappe.only_for(("Sales Manager", "Sales User", "System Manager"))
	filters = frappe._dict(filters or {})
	rows = waitlist.get_area_rows(filters.status or None, filters.from_date or None)
	for row in rows:
		row["open"] = (
			f'<a href="{waitlist.get_leads_link(row.pop("lead_names"))}">{escape_html(_("Open"))}</a>'
		)
	return get_columns(), rows


def get_columns() -> list[dict]:
	return [
		{"fieldname": "postal_code", "label": _("Postal code"), "fieldtype": "Data", "width": 110},
		{"fieldname": "suburb", "label": _("Suburb"), "fieldtype": "Data", "width": 180},
		{"fieldname": "leads", "label": _("Leads"), "fieldtype": "Int", "width": 90},
		{"fieldname": "lawn", "label": _("Lawn m²"), "fieldtype": "Int", "width": 110},
		{"fieldname": "newest", "label": _("Newest request"), "fieldtype": "Datetime", "width": 170},
		{
			"fieldname": "value",
			"label": _("Monthly value (Essential weekly)"),
			"fieldtype": "Currency",
			"width": 220,
		},
		{"fieldname": "open", "label": _("Open"), "fieldtype": "HTML", "width": 90},
	]
