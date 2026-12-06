import { DOT_INK, MEASURE_INK } from "./palette";
import { placeLabel, type Box } from "./labelPlacement";
import type { LatLngLiteral } from "./shapes";

// What both zone maps draw on top of Google's map: the dots and the zone names.

export type DotKind = "property" | "unzoned" | "waiting";

// Shows a place at its own size, so a suburb fills the map, but never closer than `maximumZoom`: a single building found
// by name would otherwise fill the screen
// Returns the listener of the zoom cap, if one was needed.
export function showPlaceOnMap(maps: any, map: any, location: LatLngLiteral, viewport: any | null, maximumZoom: number) {
  if (viewport) {
    map.fitBounds(viewport);
    return capZoom(maps, map, maximumZoom);
  }
  map.setCenter(location);
  map.setZoom(maximumZoom);
}

// After a fit has settled. Returns the listener, so a screen can remove it when it leaves the map
export function capZoom(maps: any, map: any, maximumZoom: number) {
  return maps.event.addListenerOnce(map, "idle", () => map.getZoom() > maximumZoom && map.setZoom(maximumZoom));
}

// Not clickable unless asked for: on the zone form a dot must never take a tap meant for a corner
export function createDot(maps: any, map: any, position: LatLngLiteral, kind: DotKind, isClickable = false) {
  const icon = { path: maps.SymbolPath.CIRCLE, scale: 6, fillColor: DOT_INK[kind], fillOpacity: 1, strokeColor: DOT_INK.ring, strokeWeight: 2 };
  return new maps.Marker({ map, position, icon, clickable: isClickable, zIndex: 900 });
}

export type ZoneNote = { path: LatLngLiteral[]; text: string; badge?: string; getDots: () => LatLngLiteral[] };

const SHORT_WEEKDAY_LENGTH = 3;

// A zone's name drawn on the zone map (Google's marker labels have no background, so they vanish on a satellite photo).
// It sits in the pane under the markers and never takes a tap, and it moves to where it covers no dot. A zone too small for it
// at this zoom shows it only while the pointer is over the zone.
export function createLabelClass(maps: any) {
  // Where each name was last put, and at which zoom (pixels mean something only at one zoom)
  const placed = new Map<unknown, { zoom: number; box: Box }>();
  return class MapNote extends maps.OverlayView {
    element = document.createElement("div");
    note: ZoneNote | null = null;
    isHovered = false;
    isShown = false;

    constructor(map: any) {
      super();
      Object.assign(this.element.style, { position: "absolute", pointerEvents: "none", whiteSpace: "nowrap", display: "flex", alignItems: "center", gap: "5px", padding: "2px 3px 2px 8px", borderRadius: "999px", background: "rgba(255,255,255,0.82)", color: MEASURE_INK.label, font: "600 11px/1.4 system-ui, sans-serif", boxShadow: "0 1px 3px rgba(0,0,0,0.3)", visibility: "hidden" });
      this.element.dataset.measureLabel = "";
      this.setMap(map);
    }

    onAdd() {
      (this as any).getPanes().overlayLayer.appendChild(this.element);
    }

    draw() {
      const projection = (this as any).getProjection();
      if (!this.note || !projection) return;
      const toPixel = (point: LatLngLiteral) => projection.fromLatLngToDivPixel(point);
      const zoom = (this as any).getMap().getZoom();
      const taken = [...placed].filter(([label, entry]) => label !== this && entry.zoom === zoom).map(([, entry]) => entry.box);
      const size = { width: this.element.offsetWidth, height: this.element.offsetHeight };
      const spot = placeLabel(this.note.path.map(toPixel), size, this.note.getDots().map(toPixel), taken);
      placed.set(this, { zoom, box: { left: spot.left, top: spot.top, right: spot.left + size.width, bottom: spot.top + size.height } });
      this.element.style.left = `${spot.left}px`;
      this.element.style.top = `${spot.top}px`;
      this.element.style.visibility = spot.isShown || this.isHovered ? "visible" : "hidden";
      this.isShown = spot.isShown;
    }

    onRemove() {
      placed.delete(this);
      this.element.remove();
    }

    showNote(note: ZoneNote) {
      this.note = note;
      const name = document.createElement("span");
      name.textContent = note.text;
      this.element.replaceChildren(name);
      if (note.badge) this.element.append(createBadge(note.badge));
      this.element.title = note.badge ? `${note.text} · ${note.badge}` : note.text;
      this.draw();
    }

    // The pointer over a zone shows its name even where it is too small for it
    setHovered(isHovered: boolean) {
      this.isHovered = isHovered;
      this.element.style.visibility = this.isShown || isHovered ? "visible" : "hidden";
    }
  };
}

function createBadge(weekday: string): HTMLElement {
  const badge = document.createElement("span");
  badge.textContent = weekday.slice(0, SHORT_WEEKDAY_LENGTH);
  Object.assign(badge.style, { padding: "0 6px", borderRadius: "999px", background: MEASURE_INK.label, color: "#ffffff", font: "700 10px/1.6 system-ui, sans-serif" });
  return badge;
}
