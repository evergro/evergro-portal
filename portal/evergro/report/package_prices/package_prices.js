// What each customer pays for their package, next to the rate card (spec 070)
frappe.query_reports["Package Prices"] = {
	filters: [
		{ fieldname: "source", fieldtype: "Select", label: __("Source"), options: ["", "Rate card", "Custom"] },
		{ fieldname: "differs", fieldtype: "Check", label: __("Differs from the rate card") },
		{ fieldname: "review_overdue", fieldtype: "Check", label: __("Review overdue") },
	],
	formatter(value, row, column, data, default_formatter) {
		const text = default_formatter(value, row, column, data);
		const is_red = data && ((column.fieldname === "difference" && data.difference) || (column.fieldname === "review_date" && data.is_review_overdue));
		return is_red ? `<span class="text-danger">${text}</span>` : text;
	},
};
