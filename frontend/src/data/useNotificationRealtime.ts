import { io, type Socket } from "socket.io-client";
import { reactive } from "vue";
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
// The toasts on screen, newest last, at most three (the mockup's NotificationToasts), each gone after 7 seconds
const toasts = reactive<CustomerNotification[]>([]);
const MAX_TOASTS = 3;
const SHOWN_MS = 7000;

export function dismissToast(id: string) {
  const index = toasts.findIndex((toast) => toast.id === id);
  if (index >= 0) toasts.splice(index, 1);
}

export function getSocketUrl(location: Pick<Location, "protocol" | "hostname" | "origin">, site: string, port?: number): string {
  const host = port ? `${location.protocol}//${location.hostname}:${port}` : location.origin;
  return `${host}/${site}`;
}

// What was in the list before the event is old news: only a row that was not there may become the toast
async function showArrived() {
  const list = useNotifications();
  const before = list.data ? new Set<string>(list.data.items.map((item: CustomerNotification) => item.id)) : null;
  await list.reload();
  const arrived = before ? getArrived(before, list.data?.items ?? []) : null;
  if (!arrived) return;
  toasts.push(arrived);
  if (toasts.length > MAX_TOASTS) toasts.shift();
  window.setTimeout(() => dismissToast(arrived.id), SHOWN_MS);
}

export function useNotificationRealtime() {
  if (!socket && window.sitename) {
    socket = io(getSocketUrl(window.location, window.sitename, window.socketio_port), { withCredentials: true, reconnectionAttempts: 3 });
    socket.on("notification", () => void showArrived());
  }
  return { toasts, dismissToast };
}
