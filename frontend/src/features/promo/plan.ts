import type { OfferAddOn, OfferDeal, OfferPackage } from "@/types";

// A referral's free first cut is not given when the visitor chooses a once-off clean-up (spec 032 Decision 5); the
// server applies the same rule at sign-up
export const isDealLost = (deal: OfferDeal, addOns: OfferAddOn[], chosen: string[]): boolean =>
  deal.isLostWithCleanUp && addOns.some((addOn) => chosen.includes(addOn.id) && addOn.onceOff != null);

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

// What the card pays each month: the package and the monthly add-ons, as the sign-up adds them up. A once-off add-on
// is paid once and is not in it. Null when the package has no price (a quote).
export function getMonthlyTotal(perMonth: number | null | undefined, addOns: OfferAddOn[], chosen: string[]): number | null {
  if (perMonth == null) return null;
  const extra = addOns.filter((addOn) => chosen.includes(addOn.id) && addOn.perMonth != null).reduce((sum, addOn) => sum + addOn.perMonth!, 0);
  return Math.round((perMonth + extra) * 100) / 100;
}

// A package that costs the same as a cheaper one only because an area it looks after was not drawn (Standard with no
// garden beds) looks like a pricing mistake, so it is left out with a note on what to draw (spec 041 Decision 12).
// The recommended package always shows.
export type HiddenPackage = { id: string; name: string; missing: string[] };
export function getHiddenPackages(packages: OfferPackage[], recommendedId: string | null | undefined): HiddenPackage[] {
  return packages.flatMap((item, index) => {
    const cheaper = packages.slice(0, index).find((other) => other.perMonth != null && other.perMonth === item.perMonth);
    if (!cheaper || item.id === recommendedId) return [];
    const drawn = new Set(cheaper.measures.map((row) => row.measure));
    const missing = item.measures.filter((row) => row.area <= 0 && !drawn.has(row.measure)).map((row) => MEASURE_NAMES[row.measure] ?? row.measure.toLowerCase());
    return missing.length ? [{ id: item.id, name: item.name, missing }] : [];
  });
}
