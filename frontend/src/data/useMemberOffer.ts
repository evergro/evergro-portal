import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import type { MemberOffer, MemberOfferPreview } from "@/types";

// The offer popup for this customer, or null. The server hides it while the guide is open, after an answer, and
// for a customer who did not choose to hear about promotions.
export const useMemberOffer = () =>
  createResource<MemberOffer | null>({ url: `${config.apiPath}.get_member_offer`, method: "GET", auto: true });

// Accepting changes the chosen property's plan and answers what changed (spec 033)
export const useRespondToMemberOffer = () =>
  createResource<MemberOfferPreview | null>({ url: `${config.apiPath}.respond_to_member_offer`, method: "POST" });

// The plan's price a month before and after the offer, for one property
export const useMemberOfferPreview = () =>
  createResource<MemberOfferPreview>({ url: `${config.apiPath}.get_member_offer_preview`, method: "GET" });
