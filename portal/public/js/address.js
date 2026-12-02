// The measuring map on the Address form: the same drawing as the portal, for staff (spec 019, phase 4)
frappe.ui.form.on("Address", {
	refresh(frm) {
		const wrapper = frm.fields_dict.custom_lawn_map?.$wrapper;
		if (!wrapper) return;
		if (frm.is_new()) {
			wrapper.html(`<p class="text-muted">${__("Save the address first, then measure the lawn and paving here.")}</p>`);
			return;
		}
		if (frm.doc.custom_lawn_verified) {
			wrapper.html(`<p class="text-muted">${__("The measurement is verified, so it cannot be changed. Untick Verified by staff and save to change it, then tick it again.")}</p>`);
			return;
		}
		frappe
			.require(["lawn_measure.bundle.ts", "lawn_measure.bundle.css"])
			.then(() => portal.lawn_measure.mount(frm, wrapper[0]))
			.catch((failure) => {
				console.error(failure);
				wrapper.html(`<p class="text-danger">${__("The map could not load. Check the Google Maps key.")}</p>`);
			});
	},
});
