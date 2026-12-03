// A visit whose customer asked to move it shows orange until staff answer (spec 042)
const STATUS_COLOURS = { Upcoming: "gray", Completed: "green", Skipped: "red", Rescheduled: "yellow" };

frappe.listview_settings["Service Visit"] = {
	add_fields: ["status", "customer_request"],
	get_indicator(doc) {
		if (doc.customer_request === "Reschedule requested" && doc.status === "Upcoming") {
			return [__("Reschedule requested"), "orange", "customer_request,=,Reschedule requested"];
		}
		return [__(doc.status), STATUS_COLOURS[doc.status] || "gray", `status,=,${doc.status}`];
	},
};
