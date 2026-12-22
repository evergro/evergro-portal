// The zone's area on the Route Zone form in Desk (spec 021): the measuring engine with one shape, its corners saved to `boundary`.
// A place search moves the map, and the other active zones show faint with their weekday, so a new zone is not drawn over one
// by accident (spec 030). Overlaps stay allowed. The zone's served properties show as green dots and waitlisted leads inside it
// as yellow ones, with their counts under the map (spec 034).
import { countInside, getCentre, loadGoogleMaps, loadWhenVisible, MeasureEditor, mountDeskSearch, PlaceSearch, type EditorState, type LatLngLiteral, type MapDot, type MapOutline } from "../../../frontend/src/services/measure/index";

declare const frappe: any;
declare const __: (text: string, values?: unknown[]) => string;

// A new zone opens on Johannesburg, where most of our customers are (spec 041); the search moves it anywhere
const DEFAULT_CENTRE = { lat: -26.2041, lng: 28.0473 };
const ZONE_ZOOM = 14;
// A search shows a suburb whole; a place found by name (a school, a shop) shows with its streets around it
const SEARCH_MAXIMUM_ZOOM = 16;
let current: MeasureEditor | null = null;

function getKey(): Promise<string> {
	return frappe.call({ method: "portal.api.portal.get_desk_map_key", type: "GET" }).then((response: any) => response.message);
}

type ZoneOutline = { name: string; weekday: string; boundary: LatLngLiteral[] };

function getOtherZones(frm: any): Promise<MapOutline[]> {
	return frappe.call({ method: "portal.api.portal.get_route_zone_outlines", type: "GET" }).then((response: any) =>
		(response.message as ZoneOutline[]).filter((zone) => zone.name !== frm.doc.name).map((zone) => ({ path: zone.boundary, label: zone.name, badge: __(zone.weekday) })),
	);
}

type ZonePins = { properties: LatLngLiteral[]; waiting: LatLngLiteral[] };

function getPins(frm: any): Promise<ZonePins> {
	const args = frm.is_new() ? {} : { zone: frm.doc.name };
	return frappe.call({ method: "portal.api.portal.get_route_zone_pins", type: "GET", args }).then((response: any) => response.message);
}

function getDots(pins: ZonePins): MapDot[] {
	return [...pins.properties.map((position) => ({ position, kind: "property" as const })), ...pins.waiting.map((position) => ({ position, kind: "waiting" as const }))];
}

// Every waiting pin is on the map; the count is of the pins inside the shape drawn now, saved or not
function showCounts(wrapper: HTMLElement, pins: ZonePins, path: LatLngLiteral[] | undefined) {
	const properties = pins.properties.length === 1 ? __("1 property") : __("{0} properties", [pins.properties.length]);
	(wrapper.querySelector(".pm-counts") as HTMLElement).textContent = `${properties} · ${__("{0} waiting inside", [countInside(pins.waiting, path)])}`;
}

async function mount(frm: any, wrapper: HTMLElement) {
	current?.destroy();
	wrapper.innerHTML = template();
	const box = wrapper.querySelector(".pm-map-box") as HTMLElement;
	const loaded = await loadWhenVisible(box, () => Promise.all([loadGoogleMaps(getKey), getOtherZones(frm), getPins(frm)]));
	if (!loaded) return;
	const [maps, outlines, pins] = loaded;
	const boundary: LatLngLiteral[] = frm.doc.boundary ? JSON.parse(frm.doc.boundary) : [];
	let editor: MeasureEditor | null = null;
	editor = new MeasureEditor(maps, wrapper.querySelector(".pm-map") as HTMLElement, {
		centre: boundary.length ? getCentre(boundary) : DEFAULT_CENTRE,
		shapes: boundary.length ? [{ type: "grass", path: boundary }] : [],
		outlines,
		dots: getDots(pins),
		onChange: (state) => editor && render(wrapper, state, frm, editor, pins),
	});
	if (!boundary.length) editor.zoomBy(ZONE_ZOOM - 20);
	current = editor;
	const on = (selector: string, handler: () => void) => wrapper.querySelector(selector)?.addEventListener("click", handler);
	on(".pm-undo", () => editor!.undo());
	on(".pm-finish", () => editor!.finish());
	on(".pm-delete", () => editor!.deleteSelected());
	wrapper.addEventListener("keydown", (event) => editor!.handleKey(event) && event.preventDefault());
	mountDeskSearch(wrapper.querySelector(".pm-search-box") as HTMLElement, {
		search: new PlaceSearch(maps),
		placeholder: __("Search for a suburb or place"),
		onPlace: (place) => editor!.showPlace(place.location, place.viewport, SEARCH_MAXIMUM_ZOOM),
		translate: __,
		onNotFound: () => frappe.show_alert({ message: __("No place found"), indicator: "orange" }),
	});
	render(wrapper, editor.getState(), frm, editor, pins);
}

// One zone is one shape: the first one drawn. Only a real change dirties the form.
function render(wrapper: HTMLElement, state: EditorState, frm: any, editor: MeasureEditor, pins: ZonePins) {
	(wrapper.querySelector(".pm-undo") as HTMLButtonElement).disabled = !state.drawing;
	(wrapper.querySelector(".pm-finish") as HTMLButtonElement).disabled = !state.drawing?.isClosable;
	(wrapper.querySelector(".pm-delete") as HTMLButtonElement).disabled = state.selected === null;
	const path = editor.getShapes()[0]?.path;
	showCounts(wrapper, pins, path);
	const value = path ? JSON.stringify(path) : "";
	const saved = frm.doc.boundary ? JSON.stringify(JSON.parse(frm.doc.boundary)) : "";
	if (value !== saved) frm.set_value("boundary", value);
}

function template(): string {
	return `<div class="pm-root">
	<div class="pm-bar"><div class="pm-search-box"></div></div>
	<div class="pm-map-box"><div class="pm-map" tabindex="0"></div></div>
	<div class="pm-tools">
		<span class="text-muted small pm-counts" data-testid="zone-pin-counts"></span>
		<span class="pm-gap"></span>
		<button type="button" class="btn btn-default btn-sm pm-undo">${__("Undo")}</button>
		<button type="button" class="btn btn-default btn-sm pm-finish">${__("Finish")}</button>
		<button type="button" class="btn btn-default btn-sm pm-delete">${__("Delete shape")}</button>
	</div>
	<p class="text-muted small pm-help">${__("Search for the suburb, or scroll to zoom and drag to move. Other zones show faint with their weekday. Dark green dots are the properties we serve in this zone, yellow dots every person on the waitlist, and the count under the map is of those inside the shape you have drawn. Click each corner of the zone, then the first corner, Finish or Enter. Click the zone's size to drag its corners or delete it. Only the first shape is the zone.")}</p>
</div>`;
}

frappe.provide("portal.route_zone_map");
(window as any).portal.route_zone_map.mount = mount;
