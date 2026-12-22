// The 17:30 reminder points at the Visits to close report (spec 072). ToDo's own button opens the Report record, which
// a Dispatcher may not read, so it opens the report itself
frappe.ui.form.on("ToDo", {
	refresh(frm) {
		const { reference_type, reference_name } = frm.doc;
		if (reference_type !== "Report" || reference_name !== "Visits to close") return;
		const label = __(reference_name);
		frm.remove_custom_button(label);
		frm.add_custom_button(label, () => frappe.set_route("query-report", reference_name));
	},
});
