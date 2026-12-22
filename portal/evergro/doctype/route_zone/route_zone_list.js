// The Map view of Route Zone (spec 051). Frappe's Map view draws one point per record, so it cannot show zone areas with
// other doctypes' points: for Route Zone alone its body is replaced, keeping the menu entry and the route.
// get_coords_method is what makes the view switcher offer Map.
// A zone without a window is marked: its new visits promise the customer no time (spec 072)
frappe.listview_settings["Route Zone"] = {
	get_coords_method: "portal.api.portal.get_zone_map",
	add_fields: ["default_window_start", "default_window_end"],
	get_indicator(doc) {
		if (!doc.default_window_start || !doc.default_window_end) return [__("No time window"), "orange", ""];
	},
};

if (!frappe.views.MapView.prototype.has_zone_map) {
	const replace = (name, for_route_zone) => {
		const original = frappe.views.MapView.prototype[name];
		frappe.views.MapView.prototype[name] = function (...args) {
			return this.doctype === "Route Zone" ? for_route_zone.call(this) : original.apply(this, args);
		};
	};

	replace("setup_view", function () {
		this.page.page_form.hide();
		this.page.wrapper.find(".layout-side-section, .sidebar-toggle-btn").hide();
		this.$paging_area.hide();
		this.$no_result.hide();
		this.$result.empty();
	});

	// No list query: the map has its own data, and an empty list must not hide it
	replace("refresh", function () {
		return frappe
			.require(["zone_map_view.bundle.ts", "lawn_measure.bundle.css"])
			.then(() => portal.zone_map_view.mount(this.$result.show()[0]))
			.catch((failure) => {
				console.error(failure);
				this.$result.html(`<p class="text-danger">${__("The map could not load. Check the Google Maps key.")}</p>`);
			});
	});

	frappe.views.MapView.prototype.has_zone_map = true;
}
