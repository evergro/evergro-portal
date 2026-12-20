import type { ResumedOffer } from "@/types";
import type { usePromoFlow } from "./usePromoFlow";

// The person opened the link of the Area Opened message: their own details and property fill the flow, so it can open at
// the price. They ticked the consent box when they joined the waitlist, since the request is refused without it.
export function applyResume(state: ReturnType<typeof usePromoFlow>["state"], prefill: ResumedOffer): void {
  Object.assign(state, {
    street: prefill.street,
    suburb: prefill.suburb,
    city: prefill.city,
    postalCode: prefill.postalCode,
    pin: prefill.pin,
    shapes: prefill.shapes,
    details: { name: prefill.name, email: prefill.email, phone: prefill.phone },
    consent: true,
    isWaitlisted: false,
    waitlistSuburb: "",
    packageId: "",
    isPriced: false,
  });
}

// The link is read once and then left out of the address, so it is not kept in the history or shared by accident
export const getResumeToken = (query: Record<string, unknown>): string => (typeof query.resume === "string" ? query.resume.slice(0, 100) : "");
