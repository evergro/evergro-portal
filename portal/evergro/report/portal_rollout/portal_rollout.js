frappe.query_reports["Portal Rollout"] = {
	filters: [
		{ fieldname: "customer", label: __("Customer"), fieldtype: "Link", options: "Customer" },
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: ["", "No email", "Ready to invite", "Invited", "Active"],
		},
		{
			fieldname: "subscribers_only",
			label: __("Subscribers only"),
			fieldtype: "Check",
			default: 1,
		},
	],
};
