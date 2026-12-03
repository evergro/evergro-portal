import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import type { CustomerNotification, NotificationList } from "@/types";

// The bell's list (spec 044). One resource for the whole app, so the bell's count, the side panel and the page agree
let list: ReturnType<typeof makeList> | null = null;

const makeList = () =>
  createResource<NotificationList>({ url: `${config.apiPath}.get_notifications`, method: "GET", auto: true });

export function useNotifications() {
  list ??= makeList();
  return list;
}

const markOne = () => createResource<{ unread: number }>({ url: `${config.apiPath}.mark_notification_read`, method: "POST" });
const markAll = () => createResource<{ unread: number }>({ url: `${config.apiPath}.mark_all_notifications_read`, method: "POST" });

// The row turns read at once; the server's count then replaces the local one. A push opens the portal with the id
// before the list has loaded, so an id that is not in the list is still marked, then the list reloads.
export async function markNotificationRead(id: string): Promise<void> {
  const resource = useNotifications();
  const item = resource.data?.items.find((row: CustomerNotification) => row.id === id);
  if (item?.isRead) return;
  if (item && resource.data) {
    item.isRead = true;
    resource.data.unread = Math.max(0, resource.data.unread - 1);
  }
  const result = await markOne().submit({ notification_id: id });
  if (item && resource.data && result) resource.data.unread = result.unread;
  else await resource.reload();
}

export async function markAllNotificationsRead(): Promise<void> {
  const data = useNotifications().data;
  if (!data) return;
  data.items.forEach((row: CustomerNotification) => (row.isRead = true));
  data.unread = 0;
  await markAll().submit();
}
