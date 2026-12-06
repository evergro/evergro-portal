import { capZoom, createDot, createLabelClass, showPlaceOnMap, type DotKind } from "./overlays";
import { OUTLINE_INK } from "./palette";
import { borrowMap } from "./sharedMap";
import type { LatLngLiteral } from "./shapes";

// The map of every zone and property (spec 051), the Map view of Route Zone in Desk. It only shows: nothing is drawn or saved.
// The shapes of the data are what portal.api.portal.get_zone_map returns.

export type ZoneMapZone = { name: string; weekday: string; crew: string | null; is_active: number; boundary: LatLngLiteral[]; property_count: number; waiting_count: number };
type ZoneMapPlace = LatLngLiteral & { address: string; address_line: string };
export type ZoneMapProperty = ZoneMapPlace & { customer: string; customer_name: string; zone: string | null; subscription: string | null };
export type ZoneMapWaiting = ZoneMapPlace & { lead: string; lead_name: string };
export type ZoneMapData = { zones: ZoneMapZone[]; properties: ZoneMapProperty[]; waiting: ZoneMapWaiting[] };

// What a click or a search result of our own data points at
export type MapPick = { kind: "zone"; item: ZoneMapZone } | { kind: "property"; item: ZoneMapProperty } | { kind: "waiting"; item: ZoneMapWaiting };

export type LegendEntry = { kind: DotKind; label: string; count: number };

const DEFAULT_CENTRE = { lat: -26.2041, lng: 28.0473 };
// A single dot or a tiny zone would otherwise zoom past the deepest satellite photos
const MAXIMUM_ZOOM = 17;

export function getPropertyKind(property: ZoneMapProperty): DotKind {
  return property.zone ? "property" : "unzoned";
}

export function getLegend(data: ZoneMapData): LegendEntry[] {
  const unzoned = data.properties.filter((property) => getPropertyKind(property) === "unzoned").length;
  return [
    { kind: "property", label: "In a zone", count: data.properties.length - unzoned },
    { kind: "unzoned", label: "No zone", count: unzoned },
    { kind: "waiting", label: "Waiting", count: data.waiting.length },
  ];
}

export class ZoneOverview {
  private map: any;
  private overlays: any[] = [];
  private listeners: any[] = [];
  private dotPositions: LatLngLiteral[] = [];
  // True once another screen has taken the page's map
  isReleased = false;
  private Label: any;

  constructor(
    private maps: any,
    element: HTMLElement,
    private onPick: (pick: MapPick) => void = () => {},
  ) {
    this.Label = createLabelClass(maps);
    this.map = borrowMap(maps, element, { center: DEFAULT_CENTRE, zoom: 11, mapTypeId: "hybrid", zoomControl: true }, () => {
      this.destroy();
      this.isReleased = true;
    });
  }

  // Replaces what is on the map and leaves the camera where it is; `fit` moves it
  draw(data: ZoneMapData) {
    this.clear();
    data.zones.filter((zone) => zone.boundary.length).forEach((zone) => this.addZone(zone));
    data.properties.forEach((item) => this.addDot({ kind: "property", item }, getPropertyKind(item)));
    data.waiting.forEach((item) => this.addDot({ kind: "waiting", item }, "waiting"));
  }

  // Zoomed out to show every zone and dot
  fit(data: ZoneMapData) {
    const points = [...data.zones.flatMap((zone) => zone.boundary), ...data.properties, ...data.waiting];
    if (!points.length) return;
    const bounds = new this.maps.LatLngBounds();
    points.forEach(({ lat, lng }) => bounds.extend({ lat, lng }));
    this.map.fitBounds(bounds, 32);
    this.listeners.push(capZoom(this.maps, this.map, MAXIMUM_ZOOM));
  }

  showPlace(location: LatLngLiteral, viewport: any | null) {
    this.listeners.push(showPlaceOnMap(this.maps, this.map, location, viewport, MAXIMUM_ZOOM));
  }

  // Moves to what a search found: a whole zone, or one dot with its streets around it
  focus(pick: MapPick) {
    if (pick.kind !== "zone") return this.showPlace({ lat: pick.item.lat, lng: pick.item.lng }, null);
    if (pick.item.boundary.length) this.fit({ zones: [pick.item], properties: [], waiting: [] });
  }

  destroy() {
    this.clear();
    this.listeners.forEach((listener) => listener?.remove());
    this.listeners = [];
  }

  private clear() {
    this.overlays.forEach((overlay) => overlay.setMap(null));
    this.overlays = [];
    this.dotPositions = [];
  }

  private addZone(zone: ZoneMapZone) {
    const opacity = zone.is_active ? 1 : 0.4;
    const polygon = new this.maps.Polygon({ map: this.map, paths: [zone.boundary], zIndex: 0, strokeColor: OUTLINE_INK.stroke, strokeOpacity: opacity, strokeWeight: 2, fillColor: OUTLINE_INK.fill, fillOpacity: OUTLINE_INK.fillOpacity * opacity });
    polygon.addListener("click", () => this.onPick({ kind: "zone", item: zone }));
    const note = new this.Label(this.map);
    note.showNote({ path: zone.boundary, text: zone.name, badge: zone.weekday, getDots: () => this.dotPositions });
    polygon.addListener("mouseover", () => note.setHovered(true));
    polygon.addListener("mouseout", () => note.setHovered(false));
    this.overlays.push(polygon, note);
  }

  private addDot(pick: MapPick & { item: LatLngLiteral }, kind: DotKind) {
    const position = { lat: pick.item.lat, lng: pick.item.lng };
    this.dotPositions.push(position);
    const dot = createDot(this.maps, this.map, position, kind, true);
    dot.addListener("click", () => this.onPick(pick));
    this.overlays.push(dot);
  }
}
