frappe.listview_settings["Customer"] = {
	...(frappe.listview_settings["Customer"] || {}),
	onload(listview) {
		const run = (resend) => () => invite(listview, resend);
		listview.page.add_actions_menu_item(__("Invite to portal"), run(0), true);
		listview.page.add_actions_menu_item(__("Send invite again"), run(1), true);
	},
};

function invite(listview, resend) {
	const customers = listview.get_checked_items(true);
	frappe.call({
		method: "portal.api.rollout.invite_customers",
		args: { customers: JSON.stringify(customers), resend },
		freeze: true,
		callback: ({ message }) => show_outcomes(message || []),
	});
}

function show_outcomes(outcomes) {
	const rows = outcomes
		.map((row) => `<tr><td>${frappe.utils.escape_html(row.customer)}</td><td>${frappe.utils.escape_html(row.outcome)}${row.message ? ": " + frappe.utils.escape_html(row.message) : ""}</td></tr>`)
		.join("");
	frappe.msgprint({
		title: __("Portal invites"),
		message: `<table class="table table-bordered"><tbody>${rows}</tbody></table>`,
		wide: true,
	});
}
