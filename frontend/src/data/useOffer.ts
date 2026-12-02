import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getOffer } from "@/services/api";
import type { Offer } from "@/types";

// A Campaign's public offer page (spec 024)
export function useOffer(slug: string, ref = "") {
  return createResource<Offer>({
    url: `${config.promoApiPath}.get_offer`,
    method: "GET",
    params: ref ? { slug, ref } : { slug },
    auto: true,
    ...(config.useMockApi ? { resourceFetcher: getOffer } : {}),
  });
}

export const getOfferMessage = (offer: Pick<Offer, "name" | "slug">): string =>
  `Hi Evergro, I would like the ${offer.name ?? offer.slug} offer for my lawn.`;

// WhatsApp with the offer named, or a phone call when no WhatsApp number is set
export const getOfferContactUrl = (offer: Pick<Offer, "name" | "slug">, support: { phone: string; whatsapp: string }): string => {
  if (support.whatsapp) return `https://wa.me/${support.whatsapp}?text=${encodeURIComponent(getOfferMessage(offer))}`;
  return support.phone ? `tel:${support.phone.replace(/ /g, "")}` : "";
};

export const formatEndsOn = (endsOn: string | null | undefined): string =>
  endsOn ? `Ends ${new Date(`${endsOn}T00:00:00`).toLocaleDateString("en-ZA", { day: "numeric", month: "long", year: "numeric" })}` : "";
