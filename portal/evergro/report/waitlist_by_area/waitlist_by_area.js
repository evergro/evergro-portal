frappe.query_reports["Waitlist by area"] = {
	filters: [
		{ fieldname: "from_date", label: __("From date"), fieldtype: "Date" },
		{ fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nWaitlist\nLead\nOpen\nReplied\nOpportunity\nQuotation\nLost Quotation\nInterested\nConverted\nDo Not Contact", default: "Waitlist" },
	],
	// Desk names the breadcrumb after the report's doctype's module (Frappe CRM, Contacts); this report is Evergro's (spec 041)
	onload() {
		frappe.breadcrumbs.add("Evergro");
	},
};
