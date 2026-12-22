// Quick quote (spec 070): a price typed by staff for each package and frequency, with one reason. No drawing is needed.
// The same file serves the Lead, Customer and Address forms.
frappe.provide("portal.quick_quote");

portal.quick_quote.add_button = (frm) => {
	if (frm.is_new()) return;
	frm.add_custom_button(__("Quick quote"), () => portal.quick_quote.open(frm), __("Evergro"));
};

portal.quick_quote.open = async (frm) => {
	const { message: form } = await frappe.call({ method: "portal.api.staff.get_quick_quote_form", type: "GET" });
	const prices = form.options.map((option, index) => ({
		fieldname: `price_${index}`,
		fieldtype: "Currency",
		label: __("{0}, a month", [option.name]),
		description: __("Minimum {0}. Below it a Sales Manager must submit.", [format_currency(option.floor, "ZAR")]),
	}));
	const is_address = frm.doctype === "Address";
	const address = {
		fieldname: "address",
		fieldtype: "Link",
		options: "Address",
		label: __("Property"),
		reqd: 1,
		default: is_address ? frm.doc.name : undefined,
		read_only: is_address ? 1 : 0,
		get_query: () => ({ query: "frappe.contacts.doctype.address.address.address_query", filters: { link_doctype: frm.doctype, link_name: frm.doc.name } }),
	};
	const dialog = new frappe.ui.Dialog({
		title: __("Quick quote"),
		fields: [
			address,
			...prices,
			{ fieldname: "greencare", fieldtype: "Select", label: __("GreenCare size (Premium only)"), options: ["", ...form.greencare] },
			{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 },
		],
		primary_action_label: __("Make quote"),
		primary_action: (values) =>
			frappe
				.call({
					method: "portal.api.staff.make_quick_quote",
					args: {
						address: values.address,
						options: form.options.map(({ package: name, frequency }, index) => ({ package: name, frequency, price: values[`price_${index}`] })),
						reason: values.reason,
						greencare: values.greencare,
					},
					freeze: true,
				})
				.then(({ message }) => {
					dialog.hide();
					frappe.set_route("Form", "Quotation", message);
				}),
	});
	dialog.show();
};

for (const doctype of ["Address", "Customer", "Lead"]) {
	frappe.ui.form.on(doctype, { refresh: (frm) => portal.quick_quote.add_button(frm) });
}
