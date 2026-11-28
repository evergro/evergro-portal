// Desk fills every empty Time field of a new form with the time now. A new visit has no times yet,
// or it would show to the customer as arrived. The server does the same in ServiceVisit._set_defaults.
const TIME_FIELDS = ["window_start", "window_end", "arrival_time", "finish_time"];

frappe.ui.form.on("Service Visit", {
	onload(frm) {
		if (!frm.is_new()) return;
		for (const fieldname of TIME_FIELDS) frm.doc[fieldname] = null;
		frm.refresh_fields(TIME_FIELDS);
	},
});
