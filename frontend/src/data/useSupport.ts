import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getSupport } from "@/services/api";
import type { Support } from "@/types";

// The phone and WhatsApp numbers staff keep on the default Company
export function useSupport() {
  return createResource<Support>({
    url: `${config.apiPath}.get_support`,
    method: "GET",
    auto: true,
    ...(config.useMockApi ? { resourceFetcher: getSupport } : {}),
  });
}

// tel: links do not take spaces
export const getPhoneLink = (phone: string) => `tel:${phone.replace(/ /g, "")}`;
export const getWhatsappLink = (whatsapp: string) => `https://wa.me/${whatsapp}`;
