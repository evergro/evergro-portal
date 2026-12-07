import { formatRand } from "@/data/useOfferFlow";
import type { OfferAddOn, OfferDeal, OfferPackage } from "@/types";

// A referral's free first cut is not given when the visitor chooses a once-off clean-up (spec 032 Decision 5); the
// server applies the same rule at sign-up
export const isDealLost = (deal: OfferDeal, addOns: OfferAddOn[], chosen: string[]): boolean =>
  deal.isLostWithCleanUp && addOns.some((addOn) => chosen.includes(addOn.id) && addOn.onceOff != null);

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

// The add-ons chosen, in the offer's order, and what the once-off ones add up to: they are paid once, on the first
// visit day, so they stay out of the monthly total (spec 052)
export function getAddOnTotals(addOns: OfferAddOn[], chosen: string[]): { chosen: OfferAddOn[]; onceOff: number } {
  const list = addOns.filter((addOn) => chosen.includes(addOn.id))
  return { chosen: list, onceOff: Math.round(list.reduce((sum, addOn) => sum + (addOn.onceOff ?? 0), 0) * 100) / 100 }
}

// A package that costs the same as a cheaper one only because an area it looks after was not drawn (Standard with no
// garden beds) looks like a pricing mistake, so it is left out with a note on what to draw (spec 041 Decision 12).
// The recommended package always shows.
export type HiddenPackage = { id: string; label: string; missing: string[] };
export function getHiddenPackages(packages: OfferPackage[], recommendedId: string | null | undefined): HiddenPackage[] {
  return packages.flatMap((item, index) => {
    const cheaper = packages.slice(0, index).find((other) => other.perMonth != null && other.perMonth === item.perMonth);
    if (!cheaper || item.id === recommendedId) return [];
    const drawn = new Set(cheaper.measures.map((row) => row.measure));
    const missing = item.measures.filter((row) => row.area <= 0 && !drawn.has(row.measure)).map((row) => MEASURE_NAMES[row.measure] ?? row.measure.toLowerCase());
    return missing.length ? [{ id: item.id, label: item.label, missing }] : [];
  });
}

// What an add-on costs this property (spec 045): a month, a month for the m² drawn (weed control on the paving), once
// (the clean-up), or the area still to draw. An add-on waiting for a drawing cannot be chosen.
export function getAddOnPriceText(addOn: OfferAddOn): string {
  if (addOn.missingMeasure) return `Draw your ${addOn.missingMeasure} to see this price`;
  if (addOn.area && addOn.perMonth != null) return `${formatRand(addOn.perMonth)} a month · ${addOn.area.squareMetres.toLocaleString("en-ZA")} m² of ${addOn.area.measure}`;
  if (addOn.perMonth != null) return `${formatRand(addOn.perMonth)} a month`;
  if (addOn.onceOff != null) return `${formatRand(addOn.onceOff)} once-off`;
  if (addOn.ratePerSquareMetre) return `${formatRand(addOn.ratePerSquareMetre)} per m²`;
  return "We confirm the price";
}
export const isAddOnChoosable = (addOn: OfferAddOn): boolean => !addOn.missingMeasure && !addOn.isRequired;

// The add-ons ticked when the plan opens: the visitor's own earlier choice of what is still offered, else the
// suggested ones; a required add-on is always in (spec 048 Decision 1)
export function getStartingAddOns(addOns: OfferAddOn[], chosen: string[]): string[] {
  const offered = chosen.filter((id) => addOns.some((addOn) => addOn.id === id));
  const start = offered.length ? offered : addOns.filter((addOn) => addOn.isSuggested).map((addOn) => addOn.id);
  return [...new Set([...start, ...addOns.filter((addOn) => addOn.isRequired).map((addOn) => addOn.id)])];
}

// The pills (spec 060). A package's id is `PKG-STANDARD`; its address is `?plan=standard`, so a refresh keeps the choice.
export const getPlanSlug = (id: string): string => id.replace(/^PKG-/, "").toLowerCase();
export const findPackageBySlug = (packages: OfferPackage[], slug: unknown): OfferPackage | undefined => (typeof slug === "string" ? packages.find((item) => getPlanSlug(item.id) === slug.toLowerCase()) : undefined);

// The package shown when the plan opens: the one in the address, else the visitor's earlier choice, else the one we
// recommend, else the cheapest
export function getStartingPackageId(packages: OfferPackage[], recommendedId: string | null | undefined, slug: unknown, savedId: string): string {
  const ids = packages.map((item) => item.id);
  return findPackageBySlug(packages, slug)?.id ?? (ids.includes(savedId) ? savedId : recommendedId && ids.includes(recommendedId) ? recommendedId : (ids[0] ?? ""));
}

// A tablist moves with the arrow keys, Home and End, and wraps round (the keyboard pattern of a tab bar)
export function getNextPillId(ids: string[], current: string, key: string): string | null {
  const index = ids.indexOf(current);
  if (index < 0 || !ids.length) return null;
  if (key === "ArrowRight" || key === "ArrowDown") return ids[(index + 1) % ids.length];
  if (key === "ArrowLeft" || key === "ArrowUp") return ids[(index + ids.length - 1) % ids.length];
  if (key === "Home") return ids[0];
  if (key === "End") return ids[ids.length - 1];
  return null;
}

// The frequency switch: the server's word is Fortnightly, the customer's word is Biweekly
export type FrequencyChoice = { value: "Weekly" | "Fortnightly"; label: string; hint: string };
export const FREQUENCY_CHOICES: FrequencyChoice[] = [
  { value: "Weekly", label: "Weekly", hint: "every week" },
  { value: "Fortnightly", label: "Biweekly", hint: "every 2 weeks" },
];
export const getFrequencyHint = (frequency: string): string => FREQUENCY_CHOICES.find((choice) => choice.value === frequency)?.hint ?? "every week";

// The full package for its panel: what it adds to the package below it, then everything it keeps from it
export type PlanGroups = { basedOn: string | null; added: string[]; kept: string[] };
export function getPlanGroups(packages: OfferPackage[], item: OfferPackage): PlanGroups {
  const index = packages.findIndex((other) => other.id === item.id);
  const before = index > 0 ? packages[index - 1] : null;
  if (!before) return { basedOn: null, added: [], kept: item.includes };
  return { basedOn: before.label, added: item.includes.filter((line) => !before.includes.includes(line)), kept: item.includes.filter((line) => before.includes.includes(line)) };
}

// The cards on the property's price screen (spec 045 Decision 13): the first package lists what it does; each next
// one says it has everything in the one before and lists only what it adds.
export type PlanFeatures = { basedOn: string | null; items: string[] };
export function getPlanFeatures(packages: OfferPackage[], item: OfferPackage): PlanFeatures {
  const index = packages.findIndex((other) => other.id === item.id);
  const before = index > 0 ? packages[index - 1] : null;
  if (!before) return { basedOn: null, items: item.includes };
  return { basedOn: before.label, items: item.includes.filter((line) => !before.includes.includes(line)) };
}
