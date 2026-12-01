import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getReferral } from "@/services/api";
import { copyText } from "@/services/clipboard";
import type { FriendStatus, ReferralSummary } from "@/types";

// The customer's code and link, each friend's status and the discount they add up to
export function useReferral() {
  return createResource<ReferralSummary>({
    url: `${config.apiPath}.get_referral`,
    method: "POST",
    auto: true,
    ...(config.useMockApi ? { resourceFetcher: getReferral } : {}),
  });
}

export const getFriendNote = (status: FriendStatus): string =>
  ({
    Pending: "Not started",
    Active: "Active",
    Paused: "Invoice overdue",
    Ended: "Left",
  })[status];

export const getFriendBadgeClass = (status: FriendStatus): string =>
  status === "Active" ? "bg-emerald-100 text-emerald-800" : status === "Paused" ? "bg-amber-100 text-amber-800" : "bg-stone-100 text-stone-600";

export const getRemainingFriends = (summary: Pick<ReferralSummary, "percentPerFriend" | "maxPercent" | "currentPercent">): number =>
  summary.percentPerFriend > 0 ? Math.ceil(Math.max(0, summary.maxPercent - summary.currentPercent) / summary.percentPerFriend) : 0;

export type ShareResult = "shared" | "copied" | "cancelled" | "failed";

export const getReferralLink = (summary: Pick<ReferralSummary, "url">): string => (/^https?:\/\//.test(summary.url) ? summary.url : `https://${summary.url}`);

export const getReferralMessage = (summary: Pick<ReferralSummary, "code">): string =>
  `I use Evergro Landscapers for my lawn and I love it. Use my code ${summary.code} and your first cut is free.`;

// The message and the link in one text, for WhatsApp and SMS, which take no separate link
const getReferralText = (summary: Pick<ReferralSummary, "url" | "code">): string => `${getReferralMessage(summary)} ${getReferralLink(summary)}`;

export const getWhatsAppShareUrl = (summary: Pick<ReferralSummary, "url" | "code">): string => `https://wa.me/?text=${encodeURIComponent(getReferralText(summary))}`;

// `sms:?&body=` is the form both iOS and Android open with the text filled in
export const getSmsShareUrl = (summary: Pick<ReferralSummary, "url" | "code">): string => `sms:?&body=${encodeURIComponent(getReferralText(summary))}`;

// Opens the phone's own share sheet. Where there is none (desktop, or a page on plain http) it copies the link,
// and says "failed" when the copy did not work, so the screen never claims a copy that did not happen.
export async function shareReferral(summary: Pick<ReferralSummary, "url" | "code">): Promise<ShareResult> {
  const link = getReferralLink(summary);
  if (!navigator.share) return (await copyText(link)) ? "copied" : "failed";
  try {
    await navigator.share({ title: "Evergro Landscapers", text: getReferralMessage(summary), url: link });
    return "shared";
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") return "cancelled";
    throw error;
  }
}
