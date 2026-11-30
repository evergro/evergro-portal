import { setConfig } from "frappe-ui";
import { describe, expect, it, vi } from "vitest";
import type { NotificationSettings } from "@/types";
import { useNotificationSettings, useSaveNotificationSettings } from "./useNotificationSettings";

const settings: NotificationSettings = { reminders: true, completed: true, invoices: true, promotions: false, referrals: true };

describe("useNotificationSettings", () => {
  it("reads one channel with GET", async () => {
    const fetcher = vi.fn().mockResolvedValue(settings);
    setConfig("resourceFetcher", fetcher);

    const resource = useNotificationSettings(() => "whatsapp");
    await vi.waitFor(() => expect(resource.data).toEqual(settings));

    expect(fetcher.mock.calls[0][0]).toMatchObject({
      url: "portal.api.portal.get_notification_settings",
      method: "GET",
      params: { channel: "whatsapp" },
    });
  });
});

describe("useSaveNotificationSettings", () => {
  it("posts the channel and the switches", async () => {
    const fetcher = vi.fn().mockResolvedValue(settings);
    setConfig("resourceFetcher", fetcher);

    const resource = useSaveNotificationSettings();
    await resource.submit({ channel: "email", settings });

    expect(fetcher.mock.calls[0][0]).toMatchObject({
      url: "portal.api.portal.save_notification_settings",
      method: "POST",
      params: { channel: "email", settings },
    });
  });
});
