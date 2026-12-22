// Desk fills every empty Time field of a new form with the time now. A new visit has no times yet,
// or it would show to the customer as arrived. The server does the same in ServiceVisit._set_defaults.
const TIME_FIELDS = ["window_start", "window_end", "arrival_time", "finish_time"];
const STAFF_API = "portal.api.staff";
const RESCHEDULE_REASONS = ["Rain", "Breakdown", "Public holiday", "Staff off", "Other"];

frappe.ui.form.on("Service Visit", {
	onload(frm) {
		if (!frm.is_new()) return;
		for (const fieldname of TIME_FIELDS) frm.doc[fieldname] = null;
		frm.refresh_fields(TIME_FIELDS);
	},
	refresh(frm) {
		add_reschedule_button(frm);
		if (frm.doc.__onload?.is_on_hold) {
			frm.dashboard.set_headline(__("On hold: an invoice is overdue, so the crew does not work this visit."), "red");
		}
		if (frm.doc.customer_request !== "Reschedule requested" || frm.doc.status !== "Upcoming") return;
		if (!frm.perm[0]?.write) return;
		const date = frappe.datetime.str_to_user(frm.doc.requested_date);
		frm.dashboard.set_headline(__("The customer asks to move this visit to {0}.", [date]), "orange");
		frm.add_custom_button(__("Accept reschedule"), () => accept(frm, date)).addClass("btn-primary");
		frm.add_custom_button(__("Decline reschedule"), () => decline(frm));
	},
});

function accept(frm, date) {
	frappe.confirm(__("Move this visit to {0}? A new visit is made on that day and the customer is told.", [date]), () =>
		frappe
			.call({ method: `${STAFF_API}.accept_reschedule`, args: { visit: frm.doc.name }, freeze: true })
			.then(() => {
				frappe.show_alert({ message: __("Moved to {0}.", [date]), indicator: "green" });
				frm.reload_doc();
			}),
	);
}

function decline(frm) {
	frappe.prompt(
		{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason, shown to the customer"), reqd: 1 },
		({ reason }) =>
			frappe
				.call({ method: `${STAFF_API}.decline_reschedule`, args: { visit: frm.doc.name, reason }, freeze: true })
				.then(() => {
					frappe.show_alert({ message: __("Request declined."), indicator: "orange" });
					frm.reload_doc();
				}),
		__("Decline reschedule"),
		__("Decline"),
	);
}

function add_reschedule_button(frm) {
	if (frm.is_new() || frm.doc.status !== "Upcoming" || !frm.perm[0]?.write) return;
	frm.add_custom_button(__("Reschedule"), () => reschedule(frm));
}

function reschedule(frm) {
	frappe.prompt(
		[
			{ fieldname: "date", fieldtype: "Date", label: __("New date"), reqd: 1, default: frappe.datetime.add_days(frappe.datetime.get_today(), 1) },
			{ fieldname: "reason", fieldtype: "Select", label: __("Reason, shown to the customer"), options: RESCHEDULE_REASONS, reqd: 1 },
		],
		({ date, reason }) =>
			frappe
				.call({ method: `${STAFF_API}.reschedule_visit`, args: { visit: frm.doc.name, date, reason }, freeze: true })
				.then(({ message }) => {
					frappe.show_alert({ message: __("Moved. New visit {0}.", [message]), indicator: "green" });
					frm.reload_doc();
				}),
		__("Reschedule"),
		__("Move visit"),
	);
}
