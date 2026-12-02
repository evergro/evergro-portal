import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import type { QuoteAcceptance, SharedQuote, SharedQuoteLine } from "@/types";

const path = (method: string) => `${config.promoApiPath}.${method}`;

// The quote link page (spec 035). The key in the link is the only proof, so it goes with every call
export const useSharedQuote = (name: string, key: string) =>
  createResource<SharedQuote>({ url: path("get_shared_quote"), method: "GET", params: { name, key }, auto: true });

export const useAcceptQuote = () => createResource<QuoteAcceptance>({ url: path("accept_shared_quote"), method: "POST" });

// The total the customer sees: the required lines plus the optional extras they ticked
export const getQuoteTotal = (quote: Pick<SharedQuote, "total" | "lines">, ticked: string[]): number =>
  quote.total + quote.lines.filter((line: SharedQuoteLine) => line.isOptional && ticked.includes(line.id)).reduce((sum, line) => sum + line.amount, 0);
