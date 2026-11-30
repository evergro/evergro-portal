frappe.query_reports["Portal Rollout"] = {
	filters: [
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
