import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getNotificationSettings, saveNotificationSettings } from "@/services/api";
import type { NotificationSettings } from "@/types";

// The five switches for one channel, `email` or `whatsapp`
export function useNotificationSettings(channel: () => string) {
  return createResource<NotificationSettings>({
    url: `${config.apiPath}.get_notification_settings`,
    method: "GET",
    makeParams: () => ({ channel: channel() }),
    auto: true,
    ...(config.useMockApi ? { resourceFetcher: getNotificationSettings } : {}),
  });
}

export function useSaveNotificationSettings() {
  return createResource<NotificationSettings>({
    url: `${config.apiPath}.save_notification_settings`,
    method: "POST",
    ...(config.useMockApi
      ? { resourceFetcher: (params: { settings: NotificationSettings }) => saveNotificationSettings(params.settings) }
      : {}),
  });
}
