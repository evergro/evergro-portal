import type { MeasureType } from "./shapes";

// The map palette: the one place the measuring colours live. Google draws shapes from colours given in code,
// and the Desk form has no portal stylesheet, so these are tokens in code rather than CSS variables.
// Grass is a bright lawn green and paving a warm stone, both chosen to read on a satellite photo.
export const MEASURE_PALETTE: Record<MeasureType, { label: string; fill: string; stroke: string }> = {
  grass: { label: "Grass", fill: "#3fbf4a", stroke: "#d9ff66" },
  paving: { label: "Paving", fill: "#a8896b", stroke: "#f1e3cf" },
  beds: { label: "Garden beds", fill: "#b8613a", stroke: "#ffd9c2" },
};

// The point being drawn and the shape label use the portal's brand colours (index.css --color-primary and --color-accent)
export const MEASURE_INK = { label: "#073b24", highlight: "#e5d403", vertex: "#ffffff" };

// Other zones on the zone map: faint white, so they read on a satellite photo without looking like the zone being drawn
export const OUTLINE_INK = { stroke: "#ffffff", strokeOpacity: 0.7, fill: "#ffffff", fillOpacity: 0.12 };

// Pins on the zone maps (spec 034, 051): properties in a zone in brand dark green (it reads on the zone's green fill), properties
// with no zone in red, waitlisted leads in brand yellow, all with a white ring so they read on a satellite photo
export const DOT_INK = { property: "#073b24", unzoned: "#d92d20", waiting: "#e5d403", ring: "#ffffff" };
