// The waiting pins inside the shape being drawn on the Route Zone form, counted in the browser so the count follows the
// drawing before the zone is saved (spec 062). Same even-odd rule as `route_zones.is_inside` on the server.
import { isInside } from "./labelPlacement";
import type { LatLngLiteral } from "./shapes";

export function countInside(pins: LatLngLiteral[], path: LatLngLiteral[] | undefined): number {
  if (!path || path.length < 3) return 0;
  const polygon = path.map((corner) => ({ x: corner.lng, y: corner.lat }));
  return pins.filter((pin) => isInside({ x: pin.lng, y: pin.lat }, polygon)).length;
}
