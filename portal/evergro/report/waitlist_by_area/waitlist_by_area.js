frappe.query_reports["Waitlist by area"] = {
	filters: [
		{ fieldname: "from_date", label: __("From date"), fieldtype: "Date" },
		{ fieldname: "status", label: __("Status"), fieldtype: "Link", options: "CRM Lead Status", default: "Waitlist" },
	],
	// Desk names the breadcrumb after the report's doctype's module (Frappe CRM, Contacts); this report is Evergro's (spec 041)
	onload() {
		frappe.breadcrumbs.add("Evergro");
	},
};
