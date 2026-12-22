// The measuring map on the Address form: the same drawing as the portal, for staff (spec 019, phase 4).
// Verified by staff shows the drawing read only, so staff can still see what they approved (spec 030).
// A verified drawing is priced: Make maintenance quote (to the customer or the lead; Make customer for a lead first, if wanted): every plan as an option
// at both frequencies, one of them recommended (spec 061).
frappe.ui.form.on("Address", {
	refresh(frm) {
		add_price_buttons(frm);
		const wrapper = frm.fields_dict.custom_lawn_map?.$wrapper;
		if (!wrapper) return;
		if (frm.is_new()) {
			wrapper.html(`<p class="text-muted">${__("Save the address first, then measure the lawn and paving here.")}</p>`);
			return;
		}
		frappe
			.require(["lawn_measure.bundle.ts", "lawn_measure.bundle.css"])
			.then(() => portal.lawn_measure.mount(frm, wrapper[0], { isReadOnly: Boolean(frm.doc.custom_lawn_verified) }))
			.catch((failure) => {
				console.error(failure);
				wrapper.html(`<p class="text-danger">${__("The map could not load. Check the Google Maps key.")}</p>`);
			});
	},
});

const EVERGRO = __("Evergro");

function get_link(frm, doctype) {
	return (frm.doc.links || []).find((link) => link.link_doctype === doctype)?.link_name;
}

function add_price_buttons(frm) {
	if (frm.is_new() || !frm.doc.custom_lawn_verified || frm.is_dirty()) return;
	const has_customer = Boolean(get_link(frm, "Customer"));
	// A quote goes to a Lead too: ERPNext makes the Customer when it is accepted (spec 062)
	if (has_customer || get_link(frm, "Lead")) {
		frm.add_custom_button(__("Make maintenance quote"), () => open_quotation_dialog(frm), EVERGRO);
	}
	if (!has_customer && get_link(frm, "Lead")) {
		frm.add_custom_button(
			__("Make customer"),
			// Returns nothing: Desk calls .finally on what a button returns, which frappe.call's promise does not have
			() => {
				frappe
					.call({ method: "portal.api.staff.make_customer_from_lead", args: { address: frm.doc.name }, freeze: true })
					.then(({ message }) => {
						frappe.show_alert({ message: __("Customer {0} made. Make the quotation next.", [message]), indicator: "green" });
						frm.reload_doc();
					});
			},
			EVERGRO,
		);
	}
}

const rand = (value) => format_currency(value, "ZAR");

function get_prices(address, frequency) {
	return frappe
		.call({ method: "portal.api.staff.get_property_prices", type: "GET", args: { address, frequency } })
		.then(({ message }) => message);
}

function get_package_html(prices, chosen) {
	const rows = prices.packages.map((item) => {
		const price = item.isQuote ? __("Quote by hand") : `${rand(item.perMonth)} ${__("a month")} · ${rand(item.perVisit)} ${__("a visit")}`;
		const mark = item.id === prices.recommendationId ? ` <span class="indicator-pill green">${__("Recommended")}</span>` : "";
		const weight = item.id === chosen ? "font-weight: 600;" : "";
		return `<tr style="${weight}"><td>${frappe.utils.escape_html(item.name)}${mark}</td><td class="text-right">${price}</td></tr>`;
	});
	return `<table class="table table-bordered" data-testid="quotation-prices"><tbody>${rows.join("")}</tbody></table>`;
}

function get_add_on_label(add_on) {
	const price = add_on.onceOff ? `${rand(add_on.onceOff)} ${__("once-off")}` : `${rand(add_on.perMonth)} ${__("a month")}`;
	return `${add_on.name} (${price})`;
}

async function open_quotation_dialog(frm) {
	let prices = await get_prices(frm.doc.name, "Weekly");
	const dialog = new frappe.ui.Dialog({
		title: __("Make maintenance quote"),
		fields: [
			{ fieldname: "frequency", fieldtype: "Select", label: __("Recommended frequency"), options: ["Weekly", "Fortnightly"], default: "Weekly", reqd: 1, description: __("The customer can switch between weekly and biweekly on the quote page.") },
			{ fieldname: "package", fieldtype: "Select", label: __("Recommended plan"), reqd: 1, description: __("The quote opens on this plan and its total counts it. The customer picks any plan on the page.") },
			{ fieldname: "prices", fieldtype: "HTML" },
			{ fieldname: "add_ons", fieldtype: "MultiCheck", label: __("Add-ons"), columns: 1, options: prices.addOns.map((add_on) => ({ label: get_add_on_label(add_on), value: add_on.id })) },
		],
		primary_action_label: __("Make maintenance quote"),
		primary_action: (values) =>
			frappe
				.call({
					method: "portal.api.staff.make_quotation",
					args: { address: frm.doc.name, package: values.package, frequency: values.frequency, add_ons: dialog.fields_dict.add_ons.get_checked_options() },
					freeze: true,
				})
				.then(({ message }) => {
					dialog.hide();
					frappe.set_route("Form", "Quotation", message);
				}),
	});
	const show = () => {
		const priced = prices.packages.filter((item) => !item.isQuote);
		dialog.set_df_property("package", "options", priced.map((item) => ({ label: `${item.name}, ${rand(item.perMonth)} ${__("a month")}`, value: item.id })));
		if (!priced.some((item) => item.id === dialog.get_value("package"))) dialog.set_value("package", priced.some((item) => item.id === prices.recommendationId) ? prices.recommendationId : priced[0]?.id);
		dialog.fields_dict.prices.$wrapper.html(get_package_html(prices, dialog.get_value("package")));
	};
	dialog.fields_dict.frequency.df.onchange = async () => {
		prices = await get_prices(frm.doc.name, dialog.get_value("frequency"));
		show();
	};
	dialog.fields_dict.package.df.onchange = () => dialog.fields_dict.prices.$wrapper.html(get_package_html(prices, dialog.get_value("package")));
	dialog.show();
	show();
}
