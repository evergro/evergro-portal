import frappe
from frappe import _

from portal.services.rollout import get_rollout_rows


def execute(filters: dict | None = None):
	# Office staff read the rollout; inviting stays System Manager (spec 041, rollout.invite_customers)
	frappe.only_for(("System Manager", "Sales Manager"))
	filters = frappe._dict(filters or {})
	rows = get_rollout_rows(
		[filters.customer] if filters.customer else None,
		subscribers_only=bool(int(filters.subscribers_only or 0)),
	)
	if filters.status:
		rows = [row for row in rows if row["status"] == filters.status]
	return get_columns(), rows


def get_columns() -> list[dict]:
	return [
		{
			"fieldname": "customer",
			"label": _("Customer"),
			"fieldtype": "Link",
			"options": "Customer",
			"width": 200,
		},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 130},
		{"fieldname": "email", "label": _("Email"), "fieldtype": "Data", "width": 220},
		{"fieldname": "mobile_no", "label": _("Mobile"), "fieldtype": "Data", "width": 130},
		{"fieldname": "upcoming_visits", "label": _("Upcoming visits"), "fieldtype": "Int", "width": 150},
		{"fieldname": "next_visit", "label": _("Next visit"), "fieldtype": "Date", "width": 110},
		{"fieldname": "has_card", "label": _("Saved card"), "fieldtype": "Check", "width": 100},
	]
