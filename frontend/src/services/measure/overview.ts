import { createDot, createLabelClass, type DotKind } from "./overlays";
import { OUTLINE_INK } from "./palette";
import { getCentre, type LatLngLiteral } from "./shapes";

// The map of every zone and property (spec 051), the Map view of Route Zone in Desk. It only shows: nothing is drawn or saved.
// The shapes of the data are what portal.api.portal.get_zone_map returns.

export type ZoneMapZone = { name: string; weekday: string; crew: string | null; is_active: number; boundary: LatLngLiteral[]; property_count: number; waiting_count: number };
type ZoneMapPlace = LatLngLiteral & { address: string; address_line: string };
export type ZoneMapProperty = ZoneMapPlace & { customer: string; customer_name: string; zone: string | null; subscription: string | null };
export type ZoneMapWaiting = ZoneMapPlace & { lead: string; lead_name: string };
export type ZoneMapData = { zones: ZoneMapZone[]; properties: ZoneMapProperty[]; waiting: ZoneMapWaiting[] };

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
  private Label: any;

  constructor(
    private maps: any,
    element: HTMLElement,
  ) {
    this.Label = createLabelClass(maps);
    this.map = new maps.Map(element, { center: DEFAULT_CENTRE, zoom: 11, mapTypeId: "hybrid", tilt: 0, disableDefaultUI: true, zoomControl: true, gestureHandling: "greedy", clickableIcons: false });
  }

  // Replaces what is on the map and leaves the camera where it is; `fit` moves it
  draw(data: ZoneMapData) {
    this.clear();
    data.zones.filter((zone) => zone.boundary.length).forEach((zone) => this.addZone(zone));
    data.properties.forEach((property) => this.addDot(property, getPropertyKind(property)));
    data.waiting.forEach((place) => this.addDot(place, "waiting"));
  }

  // Zoomed out to show every zone and dot
  fit(data: ZoneMapData) {
    const points = [...data.zones.flatMap((zone) => zone.boundary), ...data.properties, ...data.waiting];
    if (!points.length) return;
    const bounds = new this.maps.LatLngBounds();
    points.forEach(({ lat, lng }) => bounds.extend({ lat, lng }));
    this.map.fitBounds(bounds, 32);
    this.maps.event.addListenerOnce(this.map, "idle", () => this.map.getZoom() > MAXIMUM_ZOOM && this.map.setZoom(MAXIMUM_ZOOM));
  }

  destroy() {
    this.clear();
  }

  private clear() {
    this.overlays.forEach((overlay) => overlay.setMap(null));
    this.overlays = [];
  }

  private addZone(zone: ZoneMapZone) {
    const opacity = zone.is_active ? 1 : 0.4;
    const polygon = new this.maps.Polygon({ map: this.map, paths: [zone.boundary], zIndex: 0, strokeColor: OUTLINE_INK.stroke, strokeOpacity: opacity, strokeWeight: 2, fillColor: OUTLINE_INK.fill, fillOpacity: OUTLINE_INK.fillOpacity * opacity });
    const note = new this.Label(this.map);
    note.showNote(getCentre(zone.boundary), `${zone.name} · ${zone.weekday}`);
    this.overlays.push(polygon, note);
  }

  private addDot({ lat, lng }: LatLngLiteral, kind: DotKind) {
    this.overlays.push(createDot(this.maps, this.map, { lat, lng }, kind));
  }
}
