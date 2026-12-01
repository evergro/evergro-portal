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
	},
});
