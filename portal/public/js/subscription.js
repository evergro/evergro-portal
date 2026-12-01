// Create visits now: the daily job for this subscription, for staff who just set it up (spec 021)
frappe.ui.form.on("Subscription", {
	refresh(frm) {
		if (frm.is_new() || !frm.doc.custom_create_service_visits) return;
		frm.add_custom_button(__("Create visits now"), () =>
			frappe
				.call({ method: "portal.api.visit_schedule.create_visits_now", args: { subscription: frm.doc.name }, freeze: true })
				.then(({ message }) => frappe.show_alert({ message: message.length ? __("{0} visits created.", [message.length]) : __("No new visits: they are all there."), indicator: "green" })),
		);
	},
});
