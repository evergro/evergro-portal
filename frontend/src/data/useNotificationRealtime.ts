import { io, type Socket } from "socket.io-client";
import { ref } from "vue";
import { getArrived } from "@/features/notifications/notificationList";
import type { CustomerNotification } from "@/types";
import { useNotifications } from "./useNotifications";

// Frappe publishes "notification" to the login's own room when a Notification Log is inserted (spec 049 Decision 5).
// One socket for the app: on the event the shared list reloads, and a row not seen before becomes the toast.
declare global {
  interface Window {
    sitename?: string;
    socketio_port?: number;
  }
}

let socket: Socket | null = null;
const arrived = ref<CustomerNotification | null>(null);

export function getSocketUrl(location: Pick<Location, "protocol" | "hostname" | "origin">, site: string, port?: number): string {
  const host = port ? `${location.protocol}//${location.hostname}:${port}` : location.origin;
  return `${host}/${site}`;
}

// What was in the list before the event is old news: only a row that was not there may become the toast
async function showArrived() {
  const list = useNotifications();
  const before = list.data ? new Set<string>(list.data.items.map((item: CustomerNotification) => item.id)) : null;
  await list.reload();
  if (before) arrived.value = getArrived(before, list.data?.items ?? []) ?? arrived.value;
}

export function useNotificationRealtime() {
  if (!socket && window.sitename) {
    socket = io(getSocketUrl(window.location, window.sitename, window.socketio_port), { withCredentials: true, reconnectionAttempts: 3 });
    socket.on("notification", () => void showArrived());
  }
  return { arrived, dismiss: () => (arrived.value = null) };
}
