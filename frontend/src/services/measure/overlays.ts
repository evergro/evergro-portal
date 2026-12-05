import { DOT_INK, MEASURE_INK } from "./palette";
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

// A zone's name drawn on the zone map (Google's marker labels have no background, so they vanish on a satellite photo).
// It never takes a tap.
export function createLabelClass(maps: any) {
  return class MapNote extends maps.OverlayView {
    element = document.createElement("div");
    position: LatLngLiteral | null = null;

    constructor(map: any) {
      super();
      Object.assign(this.element.style, { position: "absolute", transform: "translate(-50%, -50%)", pointerEvents: "none", whiteSpace: "nowrap", padding: "3px 9px", borderRadius: "999px", background: "rgba(255,255,255,0.94)", color: MEASURE_INK.label, font: "700 12px/1.4 system-ui, sans-serif", boxShadow: "0 1px 4px rgba(0,0,0,0.35)", display: "none" });
      this.element.dataset.measureLabel = "";
      this.setMap(map);
    }

    onAdd() {
      (this as any).getPanes().floatPane.appendChild(this.element);
    }

    draw() {
      const point = this.position && (this as any).getProjection()?.fromLatLngToDivPixel(this.position);
      if (!point) return;
      this.element.style.left = `${point.x}px`;
      this.element.style.top = `${point.y}px`;
    }

    onRemove() {
      this.element.remove();
    }

    showNote(position: LatLngLiteral, text: string) {
      this.position = position;
      this.element.textContent = text;
      this.element.style.opacity = "0.85";
      this.element.style.display = "block";
      this.draw();
    }
  };
}
