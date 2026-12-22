import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { formatRand } from "@/data/useOfferFlow";
import type { QuoteAcceptance, SharedQuote } from "@/types";

// One quote page, two doors (spec 050): a guest's share key goes with every call, or the session says who is asking
export function useQuote(name: string, key: string | null) {
  const api = key === null ? config.apiPath : config.promoApiPath;
  const method = (portal: string, guest: string) => `${api}.${key === null ? portal : guest}`;
  const params = key === null ? { name } : { name, key };
  const quote = createResource<SharedQuote>({ url: method("get_quote", "get_shared_quote"), method: "GET", params, auto: true });
  const post = <T>(portal: string, guest: string) => {
    const resource = createResource<T>({ url: method(portal, guest), method: "POST" });
    return { resource, send: (values: Record<string, unknown> = {}) => resource.submit({ ...params, ...values }) as Promise<T> };
  };
  return {
    quote,
    accept: post<QuoteAcceptance>("accept_quote", "accept_shared_quote"),
    pay: post<{ url: string }>("pay_quote", "pay_shared_quote"),
    decline: post<SharedQuote>("decline_quote", "decline_shared_quote"),
    reopen: post<SharedQuote>("reopen_quote", "reopen_shared_quote"),
  };
}

export const useDismissQuoteCard = () => createResource({ url: `${config.apiPath}.dismiss_quote_card`, method: "POST" });

export const getErrorMessage = (failure: unknown): string => (failure as { messages?: string[] }).messages?.[0] ?? "Something went wrong. Please try again.";

// Every amount on a quote has its cents (spec 041)
export const formatMoney = (amount: number): string => formatRand(amount, true);

// A package line is only a heading for the lines under it and carries no price, so "R0,00 a month" would read as a bug
export const formatLineAmount = (amount: number): string => (amount === 0 ? "Included" : formatMoney(amount));

export const formatDay = (day: string | null | undefined): string =>
  day ? new Date(`${day}T00:00:00`).toLocaleDateString("en-ZA", { day: "numeric", month: "long", year: "numeric" }) : "";
