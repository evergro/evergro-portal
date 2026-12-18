// Copy quote link: the customer's link of a submitted quote (spec 052).
// Start subscription: the accepted quote of a verified property becomes its Subscription (spec 028).
// The server checks that the quote has a package line and is not already a subscription.
frappe.ui.form.on("Quotation", {
	refresh(frm) {
		const doc = frm.doc;
		if (doc.docstatus === 1) frm.add_custom_button(__("Copy quote link"), () => copy_quote_link(frm), __("Evergro"));
		if (doc.docstatus !== 1 || !["Customer", "Lead"].includes(doc.quotation_to) || !doc.shipping_address_name || doc.custom_subscription) return;
		frm.add_custom_button(__("Start subscription"), () => open_start_dialog(frm), __("Evergro"));
	},
});

async function copy_quote_link(frm) {
	const { message: link } = await frappe.call({ method: "portal.api.staff.get_quote_link", args: { quotation: frm.doc.name } });
	frappe.utils.copy_to_clipboard(link);
}

async function open_start_dialog(frm) {
	const { message: dates } = await frappe.call({ method: "portal.api.staff.get_start_dates", type: "GET", args: { quotation: frm.doc.name } });
	const dialog = new frappe.ui.Dialog({
		title: __("Start subscription"),
		fields: [
			{
				fieldname: "start_date",
				fieldtype: "Date",
				label: __("Start date"),
				default: dates[0],
				reqd: 1,
				description: __("The zone's next open days: {0}. The first invoice is made on this day.", [dates.map((day) => frappe.datetime.str_to_user(day)).join(", ")]),
			},
		],
		primary_action_label: __("Start subscription"),
		primary_action: ({ start_date }) =>
			frappe.call({ method: "portal.api.staff.start_subscription", args: { quotation: frm.doc.name, start_date }, freeze: true }).then(({ message }) => {
				dialog.hide();
				if (message.onceOff.length) frappe.msgprint(__("Not on the subscription, invoice these once: {0}", [message.onceOff.join(", ")]));
				frappe.set_route("Form", "Subscription", message.subscription);
			}),
	});
	dialog.show();
}
