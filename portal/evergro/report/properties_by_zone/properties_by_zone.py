import frappe
from frappe import _

from portal.services import zone_properties


def execute(filters: dict | None = None):
	"""Every served property with its zone and pin, the re-zoning work list (spec 034 Decisions 1 and 3), and what each
	running plan still lacks before visits can be made (spec 073)."""
	frappe.only_for(zone_properties.STAFF_ROLES)
	filters = frappe._dict(filters or {})
	every_row = zone_properties.get_property_rows()
	unlisted = zone_properties.get_unlisted_rows({row["subscription"] for row in every_row})
	rows = [row for row in every_row + unlisted if is_shown(row, filters)]
	return get_columns(), rows, None, None, get_summary(zone_properties.get_zone_counts(every_row))


def is_shown(row: dict, filters) -> bool:
	if filters.zone and row["zone"] != filters.zone:
		return False
	if filters.not_ready and not row["missing"]:
		return False
	if filters.no_pin and row["has_pin"]:
		return False
	return not (filters.no_zone and row["zone"])


def get_summary(counts: list[dict]) -> list[dict]:
	return [
		{
			"label": f"{count['zone']} ({_(count['weekday'])})",
			"value": get_count_text(count),
			"datatype": "Data",
			"indicator": "Red" if count["capacity"] and count["count"] > count["capacity"] else "Green",
		}
		for count in counts
	]


def get_columns() -> list[dict]:
	return [
		{
			"fieldname": "address",
			"label": _("Address"),
			"fieldtype": "Link",
			"options": "Address",
			"width": 200,
		},
		{"fieldname": "address_line", "label": _("Street"), "fieldtype": "Data", "width": 180},
		{
			"fieldname": "customer",
			"label": _("Customer"),
			"fieldtype": "Link",
			"options": "Customer",
			"width": 160,
		},
		get_subscription_column(),
		{"fieldname": "missing", "label": _("Missing for visits"), "fieldtype": "Data", "width": 260},
		{"fieldname": "zone", "label": _("Zone"), "fieldtype": "Link", "options": "Route Zone", "width": 150},
		{"fieldname": "weekday", "label": _("Weekday"), "fieldtype": "Data", "width": 100},
		{"fieldname": "has_pin", "label": _("Pin"), "fieldtype": "Check", "width": 60},
		{"fieldname": "is_verified", "label": _("Drawing verified"), "fieldtype": "Check", "width": 130},
		{"fieldname": "visits_per_month", "label": _("Visits a month"), "fieldtype": "Int", "width": 120},
		{"fieldname": "next_visit", "label": _("Next visit"), "fieldtype": "Date", "width": 110},
	]


def get_subscription_column() -> dict:
	column = {"fieldname": "subscription", "label": _("Subscription"), "fieldtype": "Data", "width": 150}
	# Desk refuses the whole report when a Link column's doctype is closed to the reader, as Subscription is to sales
	if frappe.has_permission("Subscription"):
		column.update({"fieldtype": "Link", "options": "Subscription"})
	return column


def get_count_text(count: dict) -> str:
	properties = _("1 property") if count["count"] == 1 else _("{0} properties").format(count["count"])
	if not count["capacity"]:
		return _("{0}, no limit a day").format(properties)
	return _("{0}, {1} a day").format(properties, count["capacity"])
