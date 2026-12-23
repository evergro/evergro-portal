// Saving works the preview out; submitting writes the prices; the notice goes out only when staff press it (spec 070)
frappe.ui.form.on("Price Increase", {
	refresh(frm) {
		frm.set_df_property("customers", "cannot_add_rows", true);
		frm.set_df_property("customers", "cannot_delete_rows", true);
		if (frm.is_new()) return frm.set_intro(__("Save to see every price before anything changes."), "blue");
		if (frm.doc.docstatus === 0) {
			frm.set_intro(__("This is a preview. Nothing changes until you submit it."), "blue");
			frm.add_custom_button(__("Preview again"), () => {
				frm.dirty();
				frm.save();
			});
		}
		if (frm.doc.docstatus === 1 && frm.doc.effective_date > frappe.datetime.get_today()) {
			frm.add_custom_button(__("Send notice"), () => ask_to_send(frm));
			if (!frm.doc.notice_sent_on) frm.set_intro(__("Customers have not been told yet."), "orange");
		}
	},
});

async function ask_to_send(frm) {
	const { message: notice } = await frm.call("get_notice");
	if (!notice.count) return frappe.msgprint(__("Nobody pays another price, so there is nobody to tell."));
	const state = (is_on) => (is_on ? __("on") : __("off"));
	const escape = frappe.utils.escape_html;
	const parts = [
		`<p>${__("The first customer reads:")}</p><blockquote>${escape(notice.text)}</blockquote>`,
		`<p>${__("Customers: {0}. Email is {1}, WhatsApp is {2}. The portal always shows it.", [notice.count, state(notice.channels.email), state(notice.channels.whatsapp)])}</p>`,
	];
	if (notice.without_login.length) {
		parts.push(`<p>${__("These have no login, so tell them yourself:")} ${escape(notice.without_login.join(", "))}</p>`);
	}
	frappe.confirm(`${parts.join("")}<p><b>${__("Send it now?")}</b></p>`, () =>
		frm.call({ method: "send_notice", doc: frm.doc, freeze: true }).then(({ message }) => {
			const text = [__("Told: {0}.", [message.told.length])];
			if (message.not_told.length) text.push(__("Not told, no login: {0}.", [escape(message.not_told.join(", "))]));
			frappe.msgprint(text.join("<br>"));
			frm.reload_doc();
		}),
	);
}
