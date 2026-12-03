// The shapes a customer or staff member draws on the map, and their areas.
// Plain functions with no Google or Vue, so the portal, Desk and the tests share them.
// The server (portal/services/lawn_shapes.py) works the areas out again with the same formula and keeps its own.

export type MeasureType = "grass" | "paving" | "beds";
export type LatLngLiteral = { lat: number; lng: number };
export type MeasureShape = { type: MeasureType; path: LatLngLiteral[] };
export type MeasureTotals = Record<MeasureType, number>;

export const MEASURE_TYPES: MeasureType[] = ["grass", "paving", "beds"];
export const MINIMUM_POINTS = 3;
export const MAXIMUM_POINTS = 200;

// Google's WGS84 radius, so an area here equals google.maps.geometry.spherical.computeArea
const EARTH_RADIUS = 6378137;

const toRadians = (degrees: number) => (degrees * Math.PI) / 180;

// The area of a closed path on the sphere, in m² (spherical excess of polar triangles, as Google computes it)
export function getPathArea(path: LatLngLiteral[]): number {
  if (path.length < MINIMUM_POINTS) return 0;
  let total = 0;
  let previous = path[path.length - 1];
  for (const point of path) {
    total += getPolarTriangleArea(point, previous);
    previous = point;
  }
  return Math.abs(total * EARTH_RADIUS * EARTH_RADIUS);
}

function getPolarTriangleArea(point: LatLngLiteral, previous: LatLngLiteral): number {
  const tangent = Math.tan((Math.PI / 2 - toRadians(point.lat)) / 2);
  const previousTangent = Math.tan((Math.PI / 2 - toRadians(previous.lat)) / 2);
  const deltaLongitude = toRadians(point.lng) - toRadians(previous.lng);
  const product = tangent * previousTangent;
  return 2 * Math.atan2(product * Math.sin(deltaLongitude), 1 + product * Math.cos(deltaLongitude));
}

export function getTotals(shapes: MeasureShape[]): MeasureTotals {
  const totals: MeasureTotals = { grass: 0, paving: 0, beds: 0 };
  for (const shape of shapes) totals[shape.type] += getPathArea(shape.path);
  return totals;
}

export const formatSquareMetres = (area: number): string => `${Math.round(area).toLocaleString("en-ZA")} m²`;

export const isClosable = (path: LatLngLiteral[]): boolean => path.length >= MINIMUM_POINTS;

// Shapes from the server or a form field, cleaned. Anything unreadable is dropped rather than drawn wrongly.
export function parseShapes(value: unknown): MeasureShape[] {
  const list = typeof value === "string" ? safeParse(value) : value;
  if (!Array.isArray(list)) return [];
  return list
    .filter((shape) => shape && MEASURE_TYPES.includes(shape.type) && Array.isArray(shape.path))
    .map((shape) => ({ type: shape.type as MeasureType, path: shape.path.map((point: LatLngLiteral) => ({ lat: Number(point.lat), lng: Number(point.lng) })) }))
    .filter((shape) => isClosable(shape.path));
}

function safeParse(value: string): unknown {
  try {
    return value ? JSON.parse(value) : [];
  } catch {
    return [];
  }
}

// Where to put a shape's area label: the middle of its corners
export function getCentre(path: LatLngLiteral[]): LatLngLiteral {
  const sum = path.reduce((total, point) => ({ lat: total.lat + point.lat, lng: total.lng + point.lng }), { lat: 0, lng: 0 });
  return { lat: sum.lat / path.length, lng: sum.lng / path.length };
}

// The distance between two points in metres, flat-earth: exact enough over the few metres of a garden
export function getDistance(from: LatLngLiteral, to: LatLngLiteral): number {
  const x = toRadians(to.lng - from.lng) * Math.cos(toRadians((from.lat + to.lat) / 2));
  const y = toRadians(to.lat - from.lat);
  return Math.hypot(x, y) * EARTH_RADIUS;
}
