import frappe

ITEMS = (
	("SVC-PAUSE-FEE", "Pause fee"),
	("SVC-VISIT-CREDIT", "Visit credit"),
)


def execute():
	"""The Items of the pause fee line and the missed-visit credit line (spec 061 Phase 6), and a catch-up day for every
	zone that has none. Safe to run twice."""
	group = (
		"Services"
		if frappe.db.exists("Item Group", "Services")
		else frappe.db.get_value("Item Group", {"is_group": 0})
	)
	for code, name in ITEMS:
		if not frappe.db.exists("Item", code):
			frappe.get_doc(
				{
					"doctype": "Item",
					"item_code": code,
					"item_name": name,
					"item_group": group,
					"stock_uom": "Nos",
					"is_stock_item": 0,
					"include_item_in_manufacturing": 0,
				}
			).insert(ignore_permissions=True)
	frappe.db.sql(
		"update `tabRoute Zone` set catch_up_weekday = 'Friday' where ifnull(catch_up_weekday, '') = ''"
	)
