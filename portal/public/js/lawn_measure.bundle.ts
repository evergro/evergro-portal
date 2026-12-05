// The measuring map on the Address form in Desk (spec 019, phase 4). The drawing is the portal's own engine
// (frontend/src/services/measure), so staff and customers draw the same way, with the same colours and areas.
// A verified measurement shows read only (spec 030): the drawing, its totals, zoom and the search, no drawing tools.
// The server works the areas out again on save, and refuses a changed drawing while it is verified.
import { formatSquareMetres, loadGoogleMaps, loadWhenVisible, MEASURE_PALETTE, MEASURE_TYPES, MeasureEditor, mountDeskSearch, parseShapes, PlaceSearch, type EditorState, type MeasureType } from "../../../frontend/src/services/measure/index";

// The same crosshair as the portal's MapCrosshair.vue (spec 041): a solid dot on the exact point and four arms around it
const CROSSHAIR = `<svg viewBox="0 0 48 48"><g stroke-linecap="round"><path d="M24 3v12M24 33v12M3 24h12M33 24h12" stroke="white" stroke-width="6"/><path d="M24 3v12M24 33v12M3 24h12M33 24h12" stroke="currentColor" stroke-width="2.5"/></g><circle cx="24" cy="24" r="7" fill="white"/><circle cx="24" cy="24" r="4.5" fill="currentColor"/></svg>`;

declare const frappe: any;
declare const __: (text: string) => string;

const DEFAULT_CENTRE = { lat: -26.2, lng: 28.05 };
let current: MeasureEditor | null = null;

function getKey(): Promise<string> {
	return frappe.call({ method: "portal.api.portal.get_desk_map_key", type: "GET" }).then((response: any) => response.message);
}

async function mount(frm: any, wrapper: HTMLElement, { isReadOnly = false } = {}) {
	current?.destroy();
	current = null;
	wrapper.innerHTML = template(isReadOnly);
	const box = wrapper.querySelector(".pm-map-box") as HTMLElement;
	const loaded = await loadWhenVisible(box, async () => {
		const maps = await loadGoogleMaps(getKey);
		const search = new PlaceSearch(maps);
		const centre = frm.doc.custom_latitude ? { lat: frm.doc.custom_latitude, lng: frm.doc.custom_longitude } : ((await search.findPlace(getAddressText(frm)))?.location ?? DEFAULT_CENTRE);
		return { maps, search, centre };
	});
	if (!loaded) return;
	const { maps, search, centre } = loaded;
	// The editor reports its first state while it is being made, before `editor` is set; the render below covers that
	let editor: MeasureEditor | null = null;
	editor = new MeasureEditor(maps, wrapper.querySelector(".pm-map") as HTMLElement, {
		centre,
		shapes: parseShapes(frm.doc.custom_lawn_shapes),
		pin: frm.doc.custom_latitude ? centre : null,
		isReadOnly,
		onChange: (state) => editor && render(wrapper, state, frm, editor),
		onPinMoved: (pin) => frm.set_value({ custom_latitude: pin.lat, custom_longitude: pin.lng }),
	});
	current = editor;
	bindTools(wrapper, editor);
	mountDeskSearch(wrapper.querySelector(".pm-search-box") as HTMLElement, {
		search,
		placeholder: __("Search for an address"),
		onPlace: (place) => editor!.goTo(place.location, place.viewport),
		translate: __,
		onNotFound: () => frappe.show_alert({ message: __("No address found"), indicator: "orange" }),
	});
	render(wrapper, editor.getState(), frm, editor);
}

function bindTools(wrapper: HTMLElement, editor: MeasureEditor) {
	const on = (selector: string, handler: (event: Event) => void) => wrapper.querySelector(selector)?.addEventListener("click", handler);
	MEASURE_TYPES.forEach((type) => on(`[data-type="${type}"]`, () => editor.setType(type)));
	on(".pm-undo", () => editor.undo());
	on(".pm-finish", () => editor.finish());
	on(".pm-delete", () => editor.deleteSelected());
	on(".pm-pin", () => editor.setPinMovable(!editor.getState().isPinMovable));
	on(".pm-add", () => editor.addCentrePoint());
	on(".pm-zoom-in", () => editor.zoomBy(1));
	on(".pm-zoom-out", () => editor.zoomBy(-1));
	on(".pm-full", () => {
		wrapper.querySelector(".pm-root")!.classList.toggle("pm-fullscreen");
		updateFullScreenLabel(wrapper);
	});
	wrapper.addEventListener("keydown", (event) => editor.handleKey(event) && event.preventDefault());
}

function render(wrapper: HTMLElement, state: EditorState, frm: any, editor: MeasureEditor) {
	MEASURE_TYPES.forEach((type) => {
		const button = wrapper.querySelector(`[data-type="${type}"]`);
		button?.classList.toggle("pm-active", !editor.isReadOnly && state.type === type);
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
	renderShapes(wrapper, state, editor);
	if (!editor.isReadOnly) saveToForm(frm, editor, state);
}

// Each shape's size under the map, since the shapes carry no label (spec 045); a click selects that shape to reshape it
function renderShapes(wrapper: HTMLElement, state: EditorState, editor: MeasureEditor) {
	const list = wrapper.querySelector(".pm-shapes");
	if (!list) return;
	list.replaceChildren(
		...state.shapes.map((shape, index) => {
			const chip = document.createElement(editor.isReadOnly ? "span" : "button");
			chip.className = `pm-shape${state.selected === index ? " pm-active" : ""}`;
			if (!editor.isReadOnly) {
				chip.setAttribute("type", "button");
				chip.addEventListener("click", () => editor.select(state.selected === index ? null : index));
			}
			const swatch = document.createElement("span");
			swatch.className = "pm-swatch";
			Object.assign(swatch.style, { background: MEASURE_PALETTE[shape.type].fill, borderColor: MEASURE_PALETTE[shape.type].stroke });
			chip.append(swatch, `${__(MEASURE_PALETTE[shape.type].label)} ${formatSquareMetres(shape.area)}`);
			return chip;
		}),
	);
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

// A total on a read-only map: the same look as the type button, but nothing to press
function typeTotal(type: MeasureType): string {
	const colour = MEASURE_PALETTE[type];
	return `<span class="pm-type pm-type-total" data-type="${type}"><span class="pm-swatch" style="background:${colour.fill};border-color:${colour.stroke}"></span>${__(colour.label)} <b class="pm-total"></b></span>`;
}

function template(isReadOnly: boolean): string {
	return `<div class="pm-root${isReadOnly ? " pm-read-only" : ""}">
	${isReadOnly ? `<p class="pm-verified-note">${__("Verified by staff. To change the drawing, untick <b>Verified by staff</b> and save, then tick it again.")}</p>` : ""}
	<div class="pm-bar">
		<div class="pm-search-box"></div>
		<button type="button" class="btn btn-default btn-sm pm-full">${__("Open full screen")}</button>
	</div>
	<div class="pm-map-box"><div class="pm-map" tabindex="0"></div>${isReadOnly ? "" : `<span class="pm-crosshair" aria-hidden="true">${CROSSHAIR}</span>`}</div>
	${isReadOnly ? readOnlyTools() : drawingTools()}
	<div class="pm-shapes" aria-label="${__("Shapes")}"></div>
</div>`;
}

function readOnlyTools(): string {
	return `<div class="pm-tools">
		${MEASURE_TYPES.map(typeTotal).join("")}
		<span class="pm-gap"></span>
		<button type="button" class="btn btn-default btn-sm pm-zoom-out" aria-label="${__("Zoom out")}">&minus;</button>
		<button type="button" class="btn btn-default btn-sm pm-zoom-in" aria-label="${__("Zoom in")}">+</button>
	</div>`;
}

function drawingTools(): string {
	return `<div class="pm-tools">
		${MEASURE_TYPES.map(typeButton).join("")}
		<span class="pm-gap"></span>
		<button type="button" class="btn btn-default btn-sm pm-pin">${__("Move pin")}</button>
		<button type="button" class="btn btn-default btn-sm pm-add">${__("Add point")}</button>
		<button type="button" class="btn btn-default btn-sm pm-undo">${__("Undo")}</button>
		<button type="button" class="btn btn-default btn-sm pm-finish">${__("Finish")}</button>
		<button type="button" class="btn btn-default btn-sm pm-delete">${__("Delete shape")}</button>
	</div>
	<p class="text-muted small pm-help">${__("Click the map to add points, or put the crosshair on a corner and press Add point. Click the first point, Finish or Enter to close a shape. Backspace undoes a point, Esc cancels. Click a shape's size under the map to reshape, retype or delete it. Move pin, then move the map, then Done moves the pin.")}</p>`;
}

frappe.provide("portal.lawn_measure");
(window as any).portal.lawn_measure.mount = mount;
