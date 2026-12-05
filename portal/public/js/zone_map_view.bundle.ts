// The Map view of Route Zone in Desk (spec 051): every zone and property on one map, with a legend.
// route_zone_list.js puts it in place of Frappe's own Map view.
import { DOT_INK, getLegend, loadGoogleMaps, ZoneOverview, type ZoneMapData } from "../../../frontend/src/services/measure/index";

declare const frappe: any;
declare const __: (text: string, values?: unknown[]) => string;

type Screen = { wrapper: HTMLElement; overview: ZoneOverview };
let current: Screen | null = null;

function getKey(): Promise<string> {
	return frappe.call({ method: "portal.api.portal.get_desk_map_key", type: "GET" }).then((response: any) => response.message);
}

function getData(): Promise<ZoneMapData> {
	return frappe.call({ method: "portal.api.portal.get_zone_map", type: "GET" }).then((response: any) => response.message);
}

async function mount(wrapper: HTMLElement) {
	wrapper.innerHTML = template();
	const [maps, data] = await Promise.all([loadGoogleMaps(getKey), getData()]);
	current?.overview.destroy();
	const overview = new ZoneOverview(maps, wrapper.querySelector(".zm-map") as HTMLElement);
	current = { wrapper, overview };
	show(data);
	overview.fit(data);
}

function show(data: ZoneMapData) {
	current!.overview.draw(data);
	showLegend(current!.wrapper.querySelector(".zm-legend") as HTMLElement, data);
}

function showLegend(legend: HTMLElement, data: ZoneMapData) {
	legend.replaceChildren(
		...getLegend(data).map(({ kind, label, count }) => {
			const entry = document.createElement("span");
			entry.className = "zm-legend-entry";
			const dot = document.createElement("span");
			dot.className = "zm-dot";
			dot.style.background = DOT_INK[kind];
			entry.append(dot, `${__(label)} (${count})`);
			return entry;
		}),
	);
}

function template(): string {
	return `<div class="pm-root zm-root">
	<div class="pm-map-box"><div class="zm-map" data-testid="zone-map"></div></div>
	<div class="zm-legend text-muted small" data-testid="zone-map-legend"></div>
</div>`;
}

frappe.provide("portal.zone_map_view");
(window as any).portal.zone_map_view.mount = mount;
