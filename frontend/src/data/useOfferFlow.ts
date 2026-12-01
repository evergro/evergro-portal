import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import type { MeasureShape, OfferFlow, OfferQuote } from "@/types";

// The guest steps of an offer (spec 025). Every call is public and rate limited on the server.
const path = (method: string) => `${config.promoApiPath}.${method}`;

export const useOfferFlow = (slug: string) =>
  createResource<OfferFlow>({ url: path("get_offer_flow"), method: "GET", params: { slug }, auto: true });

export const useOfferQuote = () => createResource<OfferQuote>({ url: path("get_offer_quote"), method: "POST" });

export const useSubmitOfferRequest = () => createResource<{ outcome: OfferQuote["outcome"] }>({ url: path("submit_offer_request"), method: "POST" });

// The key restricted to this site's domains, for the guest measure step
export async function fetchGuestMapKey(): Promise<string> {
  const resource = createResource<{ apiKey: string }>({ url: path("get_offer_map_key"), method: "GET" });
  return (await resource.fetch())!.apiKey;
}

export const getQuoteParams = (slug: string, answers: Record<string, string>, shapes: MeasureShape[], pin: { lat: number; lng: number }) => ({
  slug,
  answers: JSON.stringify(answers),
  shapes: JSON.stringify(shapes),
  latitude: pin.lat,
  longitude: pin.lng,
});

// Which areas the answers ask the visitor to draw. Grass is always drawn.
export function getMeasureTypes(flow: OfferFlow | undefined, answers: Record<string, string>): MeasureShape["type"][] {
  const asked = (flow?.questions ?? []).flatMap((question) => question.answers.filter((answer) => answers[question.key] === answer.key && answer.measure).map((answer) => answer.measure!));
  return ["grass", ...(["paving", "beds"] as const).filter((type) => asked.includes(type))];
}

export const formatRand = (amount: number | null | undefined): string =>
  amount == null ? "" : `R${amount.toLocaleString("en-ZA", { minimumFractionDigits: amount % 1 ? 2 : 0, maximumFractionDigits: 2 })}`;
