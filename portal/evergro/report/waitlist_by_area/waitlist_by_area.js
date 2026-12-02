frappe.query_reports["Waitlist by area"] = {
	filters: [
		{ fieldname: "from_date", label: __("From date"), fieldtype: "Date" },
		{ fieldname: "status", label: __("Status"), fieldtype: "Link", options: "CRM Lead Status", default: "Waitlist" },
	],
};
