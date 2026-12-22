frappe.query_reports["Properties by zone"] = {
	filters: [
		{ fieldname: "zone", label: __("Zone"), fieldtype: "Link", options: "Route Zone" },
		{ fieldname: "no_pin", label: __("No pin"), fieldtype: "Check" },
		{ fieldname: "no_zone", label: __("No zone"), fieldtype: "Check" },
		{ fieldname: "not_ready", label: __("Not ready for visits"), fieldtype: "Check" },
	],
	// Desk names the breadcrumb after the report's doctype's module (Frappe CRM, Contacts); this report is Evergro's (spec 041)
	onload() {
		frappe.breadcrumbs.add("Evergro");
	},
};
