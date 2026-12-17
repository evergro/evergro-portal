// The zone's area on the map, drawn with the portal's measuring engine (spec 021)
frappe.ui.form.on("Route Zone", {
	refresh(frm) {
		const wrapper = frm.fields_dict.boundary_map.$wrapper;
		frappe
			.require(["route_zone_map.bundle.ts", "lawn_measure.bundle.css"])
			.then(() => portal.route_zone_map.mount(frm, wrapper[0]))
			.catch((failure) => {
				console.error(failure);
				wrapper.html(`<p class="text-danger">${__("The map could not load. Check the Google Maps key.")}</p>`);
			});
		if (!frm.is_new() && frm.doc.is_active) {
			frm.add_custom_button(__("Send area-open messages"), () => show_area_open_preview(frm));
			frm.add_custom_button(__("Mark day rained off"), () => show_rain_dialog(frm));
		}
	},
});

// Staff read who would hear from us, then approve. Nothing is sent before the Approve button (spec 061)
function show_area_open_preview(frm) {
	frappe.call({
		method: "portal.api.staff.get_area_open_preview",
		type: "GET",
		args: { zone: frm.doc.name },
		callback({ message: rows }) {
			const waiting = rows.filter((row) => !row.isDone);
			const dialog = new frappe.ui.Dialog({
				title: __("Send area-open messages"),
				fields: [{ fieldtype: "HTML", fieldname: "preview" }],
				primary_action_label: __("Approve and send to {0}", [waiting.length]),
				primary_action() {
					frappe.call({
						method: "portal.api.staff.send_area_open_messages",
						args: { zone: frm.doc.name, leads: waiting.map((row) => row.lead) },
						freeze: true,
						callback({ message }) {
							dialog.hide();
							frappe.show_alert({ message: __("Sent to {0} people", [message.sent]), indicator: "green" });
						},
					});
				},
			});
			dialog.fields_dict.preview.$wrapper.html(get_preview_html(rows));
			if (!waiting.length) dialog.disable_primary_action();
			dialog.show();
		},
	});
}

function get_preview_html(rows) {
	if (!rows.length) return `<p>${__("Nobody on the waitlist is inside this zone.")}</p>`;
	const cells = (row) =>
		[row.name, row.suburb, row.channels.join(", ") || __("No way to reach them"), row.isDone ? __("Already told") : __("Will be told")]
			.map((text) => `<td>${frappe.utils.escape_html(text)}</td>`)
			.join("");
	const head = [__("Name"), __("Suburb"), __("Channels"), __("Status")].map((text) => `<th>${text}</th>`).join("");
	return `<p>${__("Each person gets an email and a WhatsApp with a link to their price. Nothing is sent until you approve.")}</p>
		<table class="table table-bordered"><thead><tr>${head}</tr></thead><tbody>${rows.map((row) => `<tr>${cells(row)}</tr>`).join("")}</tbody></table>`;
}

// Moves the zone's visits of one day to the catch-up day and tells each customer (spec 061 Decision 32)
function show_rain_dialog(frm) {
	frappe.prompt(
		[{ fieldname: "date", fieldtype: "Date", label: __("Day rained off"), default: frappe.datetime.get_today(), reqd: 1 }],
		({ date }) => {
			frappe.call({
				method: "portal.api.staff.mark_day_rained_off",
				args: { zone: frm.doc.name, date },
				freeze: true,
				callback({ message }) {
					const where = message.isSameWeek ? __("the catch-up day") : __("the next open day");
					frappe.show_alert({ message: __("{0} visits moved to {1} ({2})", [message.moved, message.newDay, where]), indicator: "green" });
				},
			});
		},
		__("Mark day rained off"),
		__("Move the visits and tell customers"),
	);
}
