import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import type { PushStatus } from "@/types";

// Our own Web Push (spec 044): the server's public key and whether this browser is subscribed for this login
export const usePushStatus = (endpoint: () => string | null) =>
  createResource<PushStatus>({
    url: `${config.apiPath}.get_push_status`,
    method: "GET",
    makeParams: () => (endpoint() ? { endpoint: endpoint() } : {}),
  });

export const useSavePushSubscription = () =>
  createResource<{ isSubscribed: boolean }>({ url: `${config.apiPath}.save_push_subscription`, method: "POST" });

export const useDeletePushSubscription = () =>
  createResource<{ isSubscribed: boolean }>({ url: `${config.apiPath}.delete_push_subscription`, method: "POST" });
