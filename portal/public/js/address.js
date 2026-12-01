// The pin and the lawn outline the customer drew, so staff can check them and correct them (spec 019, phase 3).
frappe.ui.form.on("Address", {
	refresh(frm) {
		if (frm.is_new()) return;
		const wrapper = frm.fields_dict.custom_lawn_map?.$wrapper;
		if (!wrapper) return;
		if (!frm.doc.custom_latitude || !frm.doc.custom_longitude) {
			wrapper.html(`<p class="text-muted">${__("The customer has not placed a pin yet.")}</p>`);
			return;
		}
		portal_load_google_maps()
			.then((maps) => portal_draw_lawn(frm, wrapper, maps))
			.catch(() => wrapper.html(`<p class="text-danger">${__("The map could not load. Check the Google Maps key.")}</p>`));
	},
});

let portal_maps_promise;

function portal_load_google_maps() {
	if (window.google?.maps?.geometry) return Promise.resolve(window.google.maps);
	portal_maps_promise ||= frappe
		.call({ method: "portal.api.portal.get_desk_map_key", type: "GET" })
		.then(
			(response) =>
				new Promise((resolve, reject) => {
					window.gm_authFailure = () => console.error("Google Maps rejected the key: check its website restrictions and enabled APIs");
					const script = document.createElement("script");
					script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(response.message)}&libraries=geometry&v=weekly`;
					script.onload = () => resolve(window.google.maps);
					script.onerror = reject;
					document.head.appendChild(script);
				}),
		)
		.catch((failure) => {
			portal_maps_promise = null;
			throw failure;
		});
	return portal_maps_promise;
}

function portal_draw_lawn(frm, wrapper, maps) {
	wrapper.html('<div class="portal-lawn-map" style="height: 380px; border-radius: 8px;"></div>');
	const centre = { lat: frm.doc.custom_latitude, lng: frm.doc.custom_longitude };
	const map = new maps.Map(wrapper.find(".portal-lawn-map")[0], { center: centre, zoom: 20, mapTypeId: "satellite", tilt: 0, streetViewControl: false });
	const pin = new maps.Marker({ map, position: centre, draggable: true, title: __("Pin") });
	const outline = JSON.parse(frm.doc.custom_lawn_outline || "[]");
	const path = new maps.MVCArray(outline.map((corner) => new maps.LatLng(corner.lat, corner.lng)));
	new maps.Polygon({ map, paths: path, editable: true, fillOpacity: 0.3 });

	pin.addListener("dragend", () => {
		const position = pin.getPosition();
		frm.set_value("custom_latitude", position.lat());
		frm.set_value("custom_longitude", position.lng());
	});
	const saveOutline = () => {
		const corners = path.getArray().map((point) => ({ lat: point.lat(), lng: point.lng() }));
		frm.set_value("custom_lawn_outline", JSON.stringify(corners));
		if (corners.length >= 3) frm.set_value("custom_lawn_area", Math.round(maps.geometry.spherical.computeArea(path) * 10) / 10);
	};
	["insert_at", "remove_at", "set_at"].forEach((name) => path.addListener(name, saveOutline));
	map.addListener("click", (event) => path.push(event.latLng));
}
