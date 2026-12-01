// The zone's area on the Route Zone form in Desk (spec 021): the measuring engine with one shape, its corners saved to `boundary`
import { getCentre, loadGoogleMaps, MeasureEditor, type EditorState, type LatLngLiteral } from "../../../frontend/src/services/measure/index";

declare const frappe: any;
declare const __: (text: string, values?: unknown[]) => string;

// Heidelberg and Sky City, where the rounds are today
const DEFAULT_CENTRE = { lat: -26.5, lng: 28.36 };
const ZONE_ZOOM = 14;
let current: MeasureEditor | null = null;

function getKey(): Promise<string> {
	return frappe.call({ method: "portal.api.portal.get_desk_map_key", type: "GET" }).then((response: any) => response.message);
}

async function mount(frm: any, wrapper: HTMLElement) {
	current?.destroy();
	wrapper.innerHTML = template();
	const maps = await loadGoogleMaps(getKey);
	const boundary: LatLngLiteral[] = frm.doc.boundary ? JSON.parse(frm.doc.boundary) : [];
	let editor: MeasureEditor | null = null;
	editor = new MeasureEditor(maps, wrapper.querySelector(".pm-map") as HTMLElement, {
		centre: boundary.length ? getCentre(boundary) : DEFAULT_CENTRE,
		shapes: boundary.length ? [{ type: "grass", path: boundary }] : [],
		onChange: (state) => editor && render(wrapper, state, frm, editor),
	});
	if (!boundary.length) editor.zoomBy(ZONE_ZOOM - 20);
	current = editor;
	const on = (selector: string, handler: () => void) => wrapper.querySelector(selector)?.addEventListener("click", handler);
	on(".pm-undo", () => editor!.undo());
	on(".pm-finish", () => editor!.finish());
	on(".pm-delete", () => editor!.deleteSelected());
	wrapper.addEventListener("keydown", (event) => editor!.handleKey(event) && event.preventDefault());
	render(wrapper, editor.getState(), frm, editor);
}

// One zone is one shape: the first one drawn. Only a real change dirties the form.
function render(wrapper: HTMLElement, state: EditorState, frm: any, editor: MeasureEditor) {
	(wrapper.querySelector(".pm-undo") as HTMLButtonElement).disabled = !state.drawing;
	(wrapper.querySelector(".pm-finish") as HTMLButtonElement).disabled = !state.drawing?.isClosable;
	(wrapper.querySelector(".pm-delete") as HTMLButtonElement).disabled = state.selected === null;
	const path = editor.getShapes()[0]?.path;
	const value = path ? JSON.stringify(path) : "";
	const saved = frm.doc.boundary ? JSON.stringify(JSON.parse(frm.doc.boundary)) : "";
	if (value !== saved) frm.set_value("boundary", value);
}

function template(): string {
	return `<div class="pm-root">
	<div class="pm-map-box"><div class="pm-map" tabindex="0"></div></div>
	<div class="pm-tools">
		<span class="pm-gap"></span>
		<button type="button" class="btn btn-default btn-sm pm-undo">${__("Undo")}</button>
		<button type="button" class="btn btn-default btn-sm pm-finish">${__("Finish")}</button>
		<button type="button" class="btn btn-default btn-sm pm-delete">${__("Delete shape")}</button>
	</div>
	<p class="text-muted small pm-help">${__("Scroll to zoom and drag to move. Click each corner of the zone, then the first corner, Finish or Enter. Click the zone's size to drag its corners or delete it. Only the first shape is the zone.")}</p>
</div>`;
}

frappe.provide("portal.route_zone_map");
(window as any).portal.route_zone_map.mount = mount;
