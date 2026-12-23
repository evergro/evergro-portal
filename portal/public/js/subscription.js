// Create visits now: the daily job for this subscription, for staff who just set it up (spec 021)
// Service Address offers only the party's own addresses (owner, 2026-12-03, spec 041); the server checks it too (spec 008)
frappe.ui.form.on("Subscription", {
	setup(frm) {
		frm.set_query("custom_service_address", () => ({
			query: "frappe.contacts.doctype.address.address.address_query",
			filters: { link_doctype: frm.doc.party_type || "Customer", link_name: frm.doc.party || "" },
		}));
		frm.set_query("custom_move_to_package", () => ({ filters: { item_code: ["like", "PKG-%-%LY"] } }));
	},
	refresh(frm) {
		// The server checks it too (spec 070)
		const is_manager = frappe.user.has_role("Sales Manager");
		for (const field of ["custom_discount_percent", "custom_discount_amount"]) frm.set_df_property(field, "read_only", is_manager ? 0 : 1);
		if (!frm.is_new() && frm.doc.status !== "Cancelled") replace_cancel_button(frm);
		if (!frm.is_new() && frm.doc.status !== "Cancelled") add_price_buttons(frm);
		show_missing_for_visits(frm);
		if (frm.is_new() || frm.doc.status === "Cancelled" || !frm.doc.custom_create_service_visits) return;
		frm.add_custom_button(__("Create visits now"), () => create_visits(frm));
	},
});

// Returns nothing: Desk calls .finally on what a button returns, which frappe.call's promise does not have
function create_visits(frm) {
	frappe
		.call({ method: "portal.api.visit_schedule.create_visits_now", args: { subscription: frm.doc.name }, freeze: true })
		.then(({ message }) => frappe.show_alert({ message: message.length ? __("{0} visits created.", [message.length]) : __("No new visits: they are all there."), indicator: "green" }));
}

// What visits still need, worked out by the server on load (spec 073)
function show_missing_for_visits(frm) {
	const missing = frm.doc.__onload?.missing_for_visits || [];
	if (!frm.is_new() && missing.length) {
		frm.set_intro(__("Before visits can be made, this plan needs: {0}.", [missing.join(", ")]), "orange");
	}
}

// Cancel asks what happens to the visits (spec 067). ERPNext's own confirm has no such choice, so its button is replaced.
function replace_cancel_button(frm) {
	frm.remove_custom_button(__("Cancel Subscription"), __("Actions"));
	frm.add_custom_button(__("Cancel Subscription"), () => ask_to_cancel(frm), __("Actions"));
}

function ask_to_cancel(frm) {
	const dialog = new frappe.ui.Dialog({
		title: __("Cancel Subscription"),
		fields: [
			{ fieldtype: "HTML", options: `<p>${__("This stops future billing. Visits after the month the customer has paid for are skipped.")}</p>` },
			{
				fieldname: "skip_all_visits",
				fieldtype: "Check",
				label: __("Skip all upcoming visits now"),
				default: 0,
				description: __("Off: visits up to the end of the month already paid for still happen. On: every upcoming visit is skipped today."),
			},
		],
		primary_action_label: __("Cancel Subscription"),
		primary_action: ({ skip_all_visits }) => {
			dialog.hide();
			frm.call("cancel_subscription", { skip_all_visits: skip_all_visits ? 1 : 0 }).then(() => frm.reload_doc());
		},
	});
	dialog.show();
}

// A price by hand, or back to today's rate card, both from the next period (spec 070)
function add_price_buttons(frm) {
	frm.add_custom_button(__("Set price by hand"), () => ask_price(frm), __("Price"));
	frm.add_custom_button(
		__("Return to rate card"),
		() =>
			frappe.confirm(__("Use today's rate card from the next period start?"), () =>
				change_price(frm, "portal.api.staff.return_to_rate_card", {}),
			),
		__("Price"),
	);
}

function change_price(frm, method, args) {
	return frappe.call({ method, args: { subscription: frm.doc.name, ...args }, freeze: true }).then(({ message }) => {
		frappe.show_alert({ message: __("The new price starts on {0}.", [frappe.datetime.str_to_user(message)]), indicator: "green" });
		frm.reload_doc();
	});
}

async function ask_price(frm) {
	const { message: form } = await frappe.call({ method: "portal.api.staff.get_quick_quote_form", type: "GET" });
	const dialog = new frappe.ui.Dialog({
		title: __("Set price by hand"),
		fields: [
			{ fieldname: "price", fieldtype: "Currency", label: __("Price a month"), reqd: 1 },
			{ fieldname: "greencare", fieldtype: "Select", label: __("GreenCare size (Premium only)"), options: ["", ...form.greencare] },
			{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 },
		],
		primary_action_label: __("Set price"),
		primary_action: (values) => change_price(frm, "portal.api.staff.set_price_by_hand", values).then(() => dialog.hide()),
	});
	dialog.show();
}
