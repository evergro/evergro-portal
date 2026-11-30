import frappe
from frappe import _

from portal.services.rollout import get_rollout_rows


def execute(filters: dict | None = None):
	frappe.only_for("System Manager")
	filters = frappe._dict(filters or {})
	rows = get_rollout_rows(subscribers_only=bool(int(filters.subscribers_only or 0)))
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
	]
