import type { OfferPackage } from "@/types";

// The plan's cards (spec 026 Decision 8). On a laptop the packages stand in price order; on a phone the recommended one
// comes first, full width, and the others follow under "Other packages". The phone order is a CSS order, so one list
// of cards serves both widths.
export const PHONE_HEADING_ORDER = 1;
export function getPhoneOrder(packages: OfferPackage[], recommendedId: string | null | undefined): Record<string, number> {
  const others = packages.filter((item) => item.id !== recommendedId);
  return Object.fromEntries([...packages.filter((item) => item.id === recommendedId).map((item) => [item.id, 0]), ...others.map((item, index) => [item.id, PHONE_HEADING_ORDER + 1 + index])]);
}

// What a package prices for this drawing: "Lawn 700 m², paving 150 m²". An area that was not drawn is not looked after
const MEASURE_NAMES: Record<string, string> = { Lawn: "lawn", Paving: "paving", "Garden beds": "garden beds", Hedge: "hedge" };
export function getMeasuredText(item: OfferPackage): string {
  const parts = item.measures.filter((row) => row.area > 0).map((row) => `${MEASURE_NAMES[row.measure] ?? row.measure.toLowerCase()} ${Math.round(row.area).toLocaleString("en-ZA")} m²`);
  const text = parts.join(", ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}
