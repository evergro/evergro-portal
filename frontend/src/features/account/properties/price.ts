import type { OfferPackage, PropertyOffer } from "@/types";

export type Frequency = "Weekly" | "Fortnightly";

// Your price (spec 028): the recommended package first, then the others in price order
export function getPriceCards(offer: PropertyOffer, frequency: Frequency): OfferPackage[] {
  const packages = frequency === "Weekly" ? offer.packages : offer.fortnightlyPackages;
  return [...packages.filter((item) => item.id === offer.recommendationId), ...packages.filter((item) => item.id !== offer.recommendationId)];
}

// The month the customer pays: the package and the monthly add-ons they ticked
export function getMonthlyTotal(offer: PropertyOffer, item: OfferPackage | undefined, addOns: string[]): number | null {
  if (!item || item.perMonth == null) return null;
  return offer.addOns.filter((addOn) => addOns.includes(addOn.id)).reduce((total, addOn) => total + (addOn.perMonth ?? 0), item.perMonth);
}

// "Tuesday 8 December", the zone's weekday said out loud. en-GB: en-ZA writes "Tuesday, 08 December"
export const formatStartDate = (day: string) => new Date(`${day}T00:00:00`).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" });
