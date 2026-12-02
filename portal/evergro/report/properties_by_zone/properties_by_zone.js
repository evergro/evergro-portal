frappe.query_reports["Properties by zone"] = {
	filters: [
		{ fieldname: "zone", label: __("Zone"), fieldtype: "Link", options: "Route Zone" },
		{ fieldname: "no_pin", label: __("No pin"), fieldtype: "Check" },
		{ fieldname: "no_zone", label: __("No zone"), fieldtype: "Check" },
	],
};
