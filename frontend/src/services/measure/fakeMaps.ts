import type { LatLngLiteral } from "./shapes";

// A small stand-in for google.maps, enough to drive MeasureEditor in Vitest. A tap goes where Google sends it:
// to the topmost clickable polygon that holds the point, else to the map.

type Listener = (event?: any) => void;

class Events {
  listeners: Record<string, Listener[]> = {};
  addListener(name: string, listener: Listener) {
    (this.listeners[name] ??= []).push(listener);
    return { remove: () => (this.listeners[name] = this.listeners[name].filter((item) => item !== listener)) };
  }
  trigger(name: string, event?: any) {
    (this.listeners[name] ?? []).slice().forEach((listener) => listener(event));
  }
}

const latLng = (point: LatLngLiteral) => ({ lat: () => point.lat, lng: () => point.lng, toJSON: () => ({ ...point }) });

class FakePath extends Events {
  constructor(public points: LatLngLiteral[]) {
    super();
  }
  getArray() {
    return this.points.map(latLng);
  }
}

// Every map made, so a test can see there is one a page
export const madeMaps: FakeMap[] = [];

export class FakeMap extends Events {
  centre: LatLngLiteral;
  zoom = 20;
  polygons: FakePolygon[] = [];
  constructor(_element: unknown, public options: any) {
    super();
    this.centre = options.center;
    madeMaps.push(this);
  }
  setOptions(options: any) {
    Object.assign(this.options, options);
    if (options.center) this.centre = options.center;
    if (options.zoom) this.zoom = options.zoom;
  }
  getCenter() {
    return latLng(this.centre);
  }
  setCenter(point: LatLngLiteral) {
    this.centre = point;
    this.trigger("center_changed");
  }
  panTo(point: LatLngLiteral) {
    this.setCenter(point);
  }
  getZoom() {
    return this.zoom;
  }
  setZoom(zoom: number) {
    this.zoom = zoom;
  }
  fitBounds() {}
  // A tap at a point, routed the way Google routes it
  tap(point: LatLngLiteral) {
    const target = [...this.polygons].reverse().find((polygon) => polygon.map && polygon.options.clickable !== false && isInside(point, polygon.path.points));
    (target ?? this).trigger("click", { latLng: latLng(point) });
  }
}

export class FakePolygon extends Events {
  map: FakeMap | null;
  path: FakePath;
  constructor(public options: any) {
    super();
    this.map = options.map;
    this.path = new FakePath([...(options.paths?.[0] ?? [])]);
    this.map?.polygons.push(this);
  }
  getPath() {
    return this.path;
  }
  setOptions(options: any) {
    Object.assign(this.options, options);
    if (options.paths) this.path.points = [...options.paths[0]];
  }
  setEditable(value: boolean) {
    this.options.editable = value;
  }
  setMap(map: FakeMap | null) {
    this.map = map;
  }
}

export class FakeMarker extends Events {
  map: FakeMap | null;
  position: LatLngLiteral;
  constructor(public options: any) {
    super();
    this.map = options.map;
    this.position = options.position;
  }
  getPosition() {
    return latLng(this.position);
  }
  setPosition(position: LatLngLiteral) {
    this.position = position;
  }
  getDraggable() {
    return Boolean(this.options.draggable);
  }
  setDraggable(value: boolean) {
    this.options.draggable = value;
  }
  setOptions(options: any) {
    Object.assign(this.options, options);
  }
  setMap(map: FakeMap | null) {
    this.map = map;
  }
}

class FakePolyline extends FakePolygon {}

// Every overlay made (a zone name), so a test can count them
export const overlays: FakeOverlay[] = [];
class FakeOverlay {
  constructor() {
    overlays.push(this);
  }
  setMap() {}
  getPanes() {
    return { floatPane: { appendChild() {} } };
  }
  getProjection() {
    return null;
  }
}

class FakeBounds {
  extend() {}
}

// Even-odd ray casting: is the point inside the closed path
function isInside(point: LatLngLiteral, path: LatLngLiteral[]): boolean {
  let inside = false;
  for (let index = 0, previous = path.length - 1; index < path.length; previous = index++) {
    const [a, b] = [path[index], path[previous]];
    if (a.lat > point.lat !== b.lat > point.lat && point.lng < ((b.lng - a.lng) * (point.lat - a.lat)) / (b.lat - a.lat) + a.lng) inside = !inside;
  }
  return inside;
}

export function createFakeMaps() {
  const maps = {
    Map: FakeMap,
    Marker: FakeMarker,
    Polygon: FakePolygon,
    Polyline: FakePolyline,
    OverlayView: FakeOverlay,
    LatLngBounds: FakeBounds,
    SymbolPath: { CIRCLE: 0 },
    event: { clearInstanceListeners() {}, addListenerOnce() {} },
  };
  return maps;
}
