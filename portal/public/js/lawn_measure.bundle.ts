// The measuring map on the Address form in Desk (spec 019, phase 4). The drawing is the portal's own engine
// (frontend/src/services/measure), so staff and customers draw the same way, with the same colours and areas.
// Staff may always edit here, also when the measurement is verified. The server works the areas out again on save.
import { formatSquareMetres, loadGoogleMaps, MEASURE_PALETTE, MEASURE_TYPES, MeasureEditor, parseShapes, PlaceSearch, type EditorState, type MeasureType } from "../../../frontend/src/services/measure/index";

declare const frappe: any;
declare const __: (text: string) => string;

const DEFAULT_CENTRE = { lat: -26.2, lng: 28.05 };
let current: MeasureEditor | null = null;

function getKey(): Promise<string> {
	return frappe.call({ method: "portal.api.portal.get_desk_map_key", type: "GET" }).then((response: any) => response.message);
}

async function mount(frm: any, wrapper: HTMLElement) {
	current?.destroy();
	current = null;
	wrapper.innerHTML = template();
	const maps = await loadGoogleMaps(getKey);
	const search = new PlaceSearch(maps);
	const centre = frm.doc.custom_latitude ? { lat: frm.doc.custom_latitude, lng: frm.doc.custom_longitude } : ((await search.findPlace(getAddressText(frm)))?.location ?? DEFAULT_CENTRE);
	// The editor reports its first state while it is being made, before `editor` is set; the render below covers that
	let editor: MeasureEditor | null = null;
	editor = new MeasureEditor(maps, wrapper.querySelector(".pm-map") as HTMLElement, {
		centre,
		shapes: parseShapes(frm.doc.custom_lawn_shapes),
		pin: frm.doc.custom_latitude ? centre : null,
		onChange: (state) => editor && render(wrapper, state, frm, editor),
		onPinMoved: (pin) => frm.set_value({ custom_latitude: pin.lat, custom_longitude: pin.lng }),
	});
	current = editor;
	bindTools(wrapper, editor, search);
	render(wrapper, editor.getState(), frm, editor);
}

function bindTools(wrapper: HTMLElement, editor: MeasureEditor, search: PlaceSearch) {
	const on = (selector: string, handler: (event: Event) => void) => wrapper.querySelector(selector)?.addEventListener("click", handler);
	MEASURE_TYPES.forEach((type) => on(`[data-type="${type}"]`, () => editor.setType(type)));
	on(".pm-undo", () => editor.undo());
	on(".pm-finish", () => editor.finish());
	on(".pm-delete", () => editor.deleteSelected());
	on(".pm-pin", () => editor.setPinMovable(!editor.getState().isPinMovable));
	on(".pm-add", () => editor.addCentrePoint());
	on(".pm-full", () => {
		wrapper.querySelector(".pm-root")!.classList.toggle("pm-fullscreen");
		updateFullScreenLabel(wrapper);
	});
	wrapper.addEventListener("keydown", (event) => editor.handleKey(event) && event.preventDefault());
	bindSearch(wrapper, editor, search);
}

function bindSearch(wrapper: HTMLElement, editor: MeasureEditor, search: PlaceSearch) {
	const input = wrapper.querySelector(".pm-search") as HTMLInputElement;
	const list = wrapper.querySelector(".pm-suggestions") as HTMLElement;
	let timer = 0;
	input.addEventListener("input", () => {
		window.clearTimeout(timer);
		timer = window.setTimeout(async () => {
			const suggestions = await search.getSuggestions(input.value);
			list.innerHTML = "";
			suggestions.forEach((suggestion) => {
				const item = document.createElement("button");
				item.type = "button";
				item.className = "dropdown-item";
				item.textContent = suggestion.text;
				item.addEventListener("click", async () => {
					list.innerHTML = "";
					input.value = suggestion.text;
					const place = await search.getPlace(suggestion);
					if (place) editor.goTo(place.location, place.viewport);
				});
				list.appendChild(item);
			});
		}, 250);
	});
	input.addEventListener("keydown", async (event) => {
		if (event.key !== "Enter") return;
		event.preventDefault();
		list.innerHTML = "";
		const place = await search.findPlace(input.value);
		if (place) editor.goTo(place.location, place.viewport);
		else frappe.show_alert({ message: __("No address found"), indicator: "orange" });
	});
}

function render(wrapper: HTMLElement, state: EditorState, frm: any, editor: MeasureEditor) {
	MEASURE_TYPES.forEach((type) => {
		const button = wrapper.querySelector(`[data-type="${type}"]`);
		button?.classList.toggle("pm-active", state.type === type);
		const total = button?.querySelector(".pm-total");
		if (total) total.textContent = formatSquareMetres(state.totals[type]);
	});
	setDisabled(wrapper, ".pm-undo", !state.drawing);
	setDisabled(wrapper, ".pm-finish", !state.drawing?.isClosable);
	setDisabled(wrapper, ".pm-delete", state.selected === null);
	const pin = wrapper.querySelector(".pm-pin");
	if (pin) pin.textContent = state.isPinMovable ? __("Done") : state.hasPin ? __("Move pin") : __("Place pin");
	pin?.classList.toggle("btn-primary", state.isPinMovable);
	wrapper.querySelector(".pm-root")?.classList.toggle("pm-moving-pin", state.isPinMovable);
	saveToForm(frm, editor, state);
}

// Only a real change dirties the form, so opening an Address does not ask to save it
function saveToForm(frm: any, editor: MeasureEditor, state: EditorState) {
	const shapes = editor.getShapes();
	const value = shapes.length ? JSON.stringify(shapes) : "";
	if (value === (frm.doc.custom_lawn_shapes || "")) return;
	if (frm.doc.custom_lawn_shapes && value && JSON.stringify(parseShapes(frm.doc.custom_lawn_shapes)) === value) return;
	frm.set_value({ custom_lawn_shapes: value, custom_lawn_area: round(state.totals.grass), custom_paving_area: round(state.totals.paving) });
}

const round = (area: number) => Math.round(area * 10) / 10;

function setDisabled(wrapper: HTMLElement, selector: string, isDisabled: boolean) {
	(wrapper.querySelector(selector) as HTMLButtonElement | null)?.toggleAttribute("disabled", isDisabled);
}

function updateFullScreenLabel(wrapper: HTMLElement) {
	const isFull = wrapper.querySelector(".pm-root")!.classList.contains("pm-fullscreen");
	wrapper.querySelector(".pm-full")!.textContent = isFull ? __("Close full screen") : __("Open full screen");
}

function getAddressText(frm: any): string {
	return [frm.doc.address_line1, frm.doc.address_line2, frm.doc.city, frm.doc.country].filter(Boolean).join(", ");
}

function typeButton(type: MeasureType): string {
	const colour = MEASURE_PALETTE[type];
	return `<button type="button" class="btn btn-default pm-type" data-type="${type}"><span class="pm-swatch" style="background:${colour.fill};border-color:${colour.stroke}"></span>${__(colour.label)} <b class="pm-total"></b></button>`;
}

function template(): string {
	return `<div class="pm-root">
	<div class="pm-bar">
		<div class="pm-search-box"><input class="form-control pm-search" type="search" placeholder="${__("Search for an address")}" autocomplete="off"><div class="pm-suggestions dropdown-menu"></div></div>
		<button type="button" class="btn btn-default btn-sm pm-full">${__("Open full screen")}</button>
	</div>
	<div class="pm-map-box"><div class="pm-map" tabindex="0"></div><span class="pm-crosshair" aria-hidden="true"></span></div>
	<div class="pm-tools">
		${MEASURE_TYPES.map(typeButton).join("")}
		<span class="pm-gap"></span>
		<button type="button" class="btn btn-default btn-sm pm-pin">${__("Move pin")}</button>
		<button type="button" class="btn btn-default btn-sm pm-add">${__("Add point")}</button>
		<button type="button" class="btn btn-default btn-sm pm-undo">${__("Undo")}</button>
		<button type="button" class="btn btn-default btn-sm pm-finish">${__("Finish")}</button>
		<button type="button" class="btn btn-default btn-sm pm-delete">${__("Delete shape")}</button>
	</div>
	<p class="text-muted small pm-help">${__("Click the map to add points, or put the crosshair on a corner and press Add point. Click the first point, Finish or Enter to close a shape. Backspace undoes a point, Esc cancels. Click a shape's size to reshape, retype or delete it. Move pin, then move the map, then Done moves the pin.")}</p>
</div>`;
}

frappe.provide("portal.lawn_measure");
(window as any).portal.lawn_measure.mount = mount;
