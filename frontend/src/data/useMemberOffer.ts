import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import type { MemberOffer } from "@/types";

// The offer popup for this customer, or null. The server hides it while the guide is open, after an answer, and
// for a customer who did not choose to hear about promotions.
export const useMemberOffer = () =>
  createResource<MemberOffer | null>({ url: `${config.apiPath}.get_member_offer`, method: "GET", auto: true });

export const useRespondToMemberOffer = () => createResource({ url: `${config.apiPath}.respond_to_member_offer`, method: "POST" });
