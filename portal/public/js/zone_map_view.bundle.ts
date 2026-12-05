// The Map view of Route Zone in Desk (spec 051): every zone and property on one map, with a legend, a search and a card for
// what was clicked.
// route_zone_list.js puts it in place of Frappe's own Map view.
import { DOT_INK, findInZoneMap, getCard, getLegend, loadGoogleMaps, mountDeskSearch, PlaceSearch, ZoneOverview, type MapPick, type ZoneMapData } from "../../../frontend/src/services/measure/index";

declare const frappe: any;
declare const __: (text: string, values?: unknown[]) => string;

type Screen = { wrapper: HTMLElement; overview: ZoneOverview; data: ZoneMapData };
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
	const overview = new ZoneOverview(maps, wrapper.querySelector(".zm-map") as HTMLElement, showCard);
	current = { wrapper, overview, data };
	show(data);
	overview.fit(data);
	mountSearch(maps);
}

// Our own zones, customers and addresses first, then Google's addresses
function mountSearch(maps: any) {
	const screen = current!;
	mountDeskSearch(screen.wrapper.querySelector(".pm-search-box") as HTMLElement, {
		search: new PlaceSearch(maps),
		placeholder: __("Search a zone, customer or address"),
		getLocalResults: (text) =>
			findInZoneMap(screen.data, text).map((match) => ({
				text: match.text,
				pick: () => {
					screen.overview.focus(match.pick);
					showCard(match.pick);
				},
			})),
		onPlace: (place) => screen.overview.showPlace(place.location, place.viewport),
		translate: __,
		onNotFound: () => frappe.show_alert({ message: __("No place found"), indicator: "orange" }),
	});
}

function showCard(pick: MapPick) {
	const card = current!.wrapper.querySelector(".zm-card") as HTMLElement;
	const { title, rows, links } = getCard(pick);
	const close = element("button", "zm-close btn btn-default btn-xs", "×");
	close.setAttribute("type", "button");
	close.setAttribute("aria-label", __("Close"));
	close.addEventListener("click", () => (card.hidden = true));
	const details = element("dl", "zm-details", "");
	rows.forEach(([label, value]) => details.append(element("dt", "text-muted", __(label)), element("dd", "", __(value))));
	const actions = element("div", "zm-links", "");
	links.forEach(([label, route]) => {
		const link = element("a", "btn btn-default btn-sm", __(label));
		link.setAttribute("href", route);
		actions.append(link);
	});
	card.replaceChildren(close, element("h5", "", title), details, actions);
	card.hidden = false;
}

// textContent only: customer and address names are what people typed
function element(tag: string, className: string, text: string): HTMLElement {
	const node = document.createElement(tag);
	node.className = className;
	node.textContent = text;
	return node;
}

function show(data: ZoneMapData) {
	current!.data = data;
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
	<div class="pm-bar"><div class="pm-search-box"></div></div>
	<div class="pm-map-box">
		<div class="zm-map" data-testid="zone-map"></div>
		<div class="zm-card" data-testid="zone-map-card" role="region" aria-label="${__("Details")}" hidden></div>
	</div>
	<div class="zm-legend text-muted small" data-testid="zone-map-legend"></div>
</div>`;
}

frappe.provide("portal.zone_map_view");
(window as any).portal.zone_map_view.mount = mount;
