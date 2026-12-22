// Visits whose day has passed and that nobody has closed (spec 072). Tick rows, then close them.
frappe.query_reports["Visits to close"] = {
	get_datatable_options: (options) => Object.assign(options, { checkboxColumn: true }),
	onload(report) {
		if (!frappe.model.can_write("Service Visit")) return;
		report.page.add_inner_button(__("Mark completed"), () => with_ticked((visits) => confirm_completed(visits)));
		report.page.add_inner_button(__("Did not happen"), () => with_ticked((visits) => ask_reason(visits)));
	},
};

function with_ticked(action) {
	const report = frappe.query_report;
	const visits = report.datatable.rowmanager
		.getCheckedRows()
		.map((index) => report.data[index]?.visit)
		.filter(Boolean);
	if (!visits.length) return frappe.msgprint(__("Tick the visits first."));
	action(visits);
}

function confirm_completed(visits) {
	frappe.confirm(__("Mark these visits completed: {0}?", [visits.length]), () => close("close_visits", { visits }));
}

function ask_reason(visits) {
	frappe.prompt(
		{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason, shown to the customer"), reqd: 1 },
		({ reason }) => close("mark_visits_not_done", { visits, reason }),
		__("Did not happen: {0}", [visits.length]),
		__("Save"),
	);
}

function close(method, args) {
	frappe.call({ method: `portal.api.staff.${method}`, args, freeze: true }).then(({ message }) => {
		show_result(message);
		frappe.query_report.refresh();
	});
}

function show_result({ closed, left }) {
	const rows = left.map(
		(row) => `<li>${frappe.utils.get_form_link("Service Visit", row.visit, true)}: ${frappe.utils.escape_html(row.reason)}</li>`,
	);
	const text = [__("Visits closed: {0}.", [closed.length])];
	if (left.length) text.push(__("Left as they were: {0}.", [left.length]), `<ul>${rows.join("")}</ul>`);
	frappe.msgprint({ title: __("Visits to close"), message: text.join("<br>"), indicator: left.length ? "orange" : "green" });
}
