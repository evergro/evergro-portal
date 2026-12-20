import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import type { MeasureShape, OfferFlow, OfferQuote, OfferSignUp, OpenDay, PaymentChoices, ResumedOffer } from "@/types";

// The guest steps of an offer (spec 025). Every call is public and rate limited on the server.
const path = (method: string) => `${config.promoApiPath}.${method}`;

export const useOfferFlow = (slug: string) =>
  createResource<OfferFlow>({ url: path("get_offer_flow"), method: "GET", params: { slug }, auto: true });

export const useOfferQuote = () => createResource<OfferQuote>({ url: path("get_offer_quote"), method: "POST" });

export const useSubmitOfferRequest = () => createResource<{ outcome: OfferQuote["outcome"]; suburb?: string }>({ url: path("submit_offer_request"), method: "POST" });

// Sign-up from a priced offer (spec 029): the first visit days of the pin's zone, then the one call that makes the account
export const useOpenDays = () => createResource<OpenDay[]>({ url: path("get_open_days"), method: "POST" });

export const usePaymentChoices = () => createResource<PaymentChoices>({ url: path("get_payment_choices"), method: "POST" });

export const useStartSubscription = () => createResource<OfferSignUp>({ url: path("start_subscription"), method: "POST" });

// The link in the Area Opened message: one call that gives the person back their own details and property (spec 061)
export const useResumeOffer = () => createResource<ResumedOffer>({ url: path("resume_offer"), method: "POST" });

// Whether we work where the pin is. The visitor is not told here: a pin outside every zone goes on to the details
export async function fetchServiceArea(pin: { lat: number; lng: number }): Promise<{ isServed: boolean; weekday: string | null }> {
  const resource = createResource<{ isServed: boolean; weekday: string | null }>({ url: path("check_service_area"), method: "POST" });
  return (await resource.submit({ latitude: pin.lat, longitude: pin.lng }))!;
}

// The key restricted to this site's domains, for the guest measure step
export async function fetchGuestMapKey(): Promise<string> {
  const resource = createResource<{ apiKey: string }>({ url: path("get_offer_map_key"), method: "GET" });
  return (await resource.fetch())!.apiKey;
}

export const getQuoteParams = (slug: string, answers: Record<string, string>, shapes: MeasureShape[], pin: { lat: number; lng: number }, frequency = "") => ({
  slug,
  frequency: frequency || undefined,
  answers: JSON.stringify(answers),
  shapes: JSON.stringify(shapes),
  latitude: pin.lat,
  longitude: pin.lng,
});

// alwaysCents: a quote reads like an invoice, so R1 000,00 sits beside R1 678,40 (spec 041)
export const formatRand = (amount: number | null | undefined, alwaysCents = false): string =>
  amount == null ? "" : `R${amount.toLocaleString("en-ZA", { minimumFractionDigits: alwaysCents || amount % 1 ? 2 : 0, maximumFractionDigits: 2 })}`;
