// Where a zone's name goes so it never hides a dot (spec 054). Plain pixel geometry with no Google or Vue, so the zone maps
// and the tests share it.

export type Point = { x: number; y: number };
export type Size = { width: number; height: number };
export type Box = { left: number; top: number; right: number; bottom: number };
export type LabelSpot = { left: number; top: number; isShown: boolean };

// Space between the label and the edge of the zone
const GAP = 6;
// A dot is 12 px across with its ring; this is how far from its centre a label must stay
const DOT_CLEARANCE = 12;
// A label wider than this share of its zone is too big for it at this zoom
const LARGEST_SHARE = 0.9;
const ROWS = [0, 0.25, 0.5, 0.75, 1];

export function getBox(points: Point[]): Box {
  const xs = points.map((point) => point.x);
  const ys = points.map((point) => point.y);
  return { left: Math.min(...xs), top: Math.min(...ys), right: Math.max(...xs), bottom: Math.max(...ys) };
}

// Even-odd ray casting
export function isInside(point: Point, polygon: Point[]): boolean {
  let inside = false;
  for (let index = 0, previous = polygon.length - 1; index < polygon.length; previous = index++) {
    const [a, b] = [polygon[index], polygon[previous]];
    if (a.y > point.y !== b.y > point.y && point.x < ((b.x - a.x) * (point.y - a.y)) / (b.y - a.y) + a.x) inside = !inside;
  }
  return inside;
}

function getCovered(spot: { left: number; top: number }, size: Size, dots: Point[], taken: Box[]): number {
  const overlapping = taken.filter((box) => spot.left < box.right && spot.left + size.width > box.left && spot.top < box.bottom && spot.top + size.height > box.top);
  return overlapping.length + dots.filter((dot) => dot.x > spot.left - DOT_CLEARANCE && dot.x < spot.left + size.width + DOT_CLEARANCE && dot.y > spot.top - DOT_CLEARANCE && dot.y < spot.top + size.height + DOT_CLEARANCE).length;
}

function isLabelInside(spot: { left: number; top: number }, size: Size, polygon: Point[]): boolean {
  const { left, top } = spot;
  const corners = [{ x: left, y: top }, { x: left + size.width, y: top }, { x: left, y: top + size.height }, { x: left + size.width, y: top + size.height }];
  return corners.every((corner) => isInside(corner, polygon));
}

// Candidates in the order of preference: inside the zone from its top edge down (middle, left, right), then above and below it
function getCandidates(box: Box, size: Size): { left: number; top: number; isOutside: boolean }[] {
  const middle = (box.left + box.right - size.width) / 2;
  const lefts = [middle, box.left + GAP, box.right - GAP - size.width];
  const inside = ROWS.flatMap((row) => {
    const top = box.top + GAP + row * (box.bottom - box.top - 2 * GAP - size.height);
    return lefts.map((left) => ({ left, top, isOutside: false }));
  });
  const outside = [-1, 1].flatMap((side) => {
    const top = side < 0 ? box.top - GAP - size.height : box.bottom + GAP;
    const row = side < 0 ? -size.height - 2 : size.height + 2;
    return [middle, box.left, box.right - size.width].flatMap((left) => [top, top + row].map((rowTop) => ({ left, top: rowTop, isOutside: true })));
  });
  return [...inside, ...outside];
}

// The first spot that covers no dot. A zone too small to hold its name at this zoom gets it just above or below the zone. When no
// spot at all is free, the name is hidden until the pointer is over the zone.
// `taken` holds the places of the names already put down, so two names do not sit on each other.
export function placeLabel(polygon: Point[], size: Size, dots: Point[], taken: Box[] = []): LabelSpot {
  const box = getBox(polygon);
  const candidates = getCandidates(box, size);
  const isTooSmall = size.width > (box.right - box.left) * LARGEST_SHARE;
  const free = candidates.find((candidate) => (candidate.isOutside || (!isTooSmall && isLabelInside(candidate, size, polygon))) && getCovered(candidate, size, dots, taken) === 0);
  if (free) return { left: free.left, top: free.top, isShown: true };
  const above = candidates.find((candidate) => candidate.isOutside)!;
  return { left: above.left, top: above.top, isShown: false };
}
