// The browser side of our own Web Push (spec 044). The server keeps one subscription per browser; this file asks the
// browser for it, only after a tap, never on load.
import { useDeletePushSubscription, useSavePushSubscription } from "@/data/usePush";

export type PushBlock = "iphone-tab" | "unsupported" | "denied" | null;

export interface PushEnvironment {
  userAgent: string;
  isStandalone: boolean;
  isSupported: boolean;
  permission: NotificationPermission | "unsupported";
}

// Why the switch cannot be turned on here. An iPhone gets push only in the home-screen app (iOS 16.4 and later)
export function getPushBlock(env: PushEnvironment): PushBlock {
  if (/iPhone|iPad|iPod/.test(env.userAgent) && !env.isStandalone) return "iphone-tab";
  if (!env.isSupported) return "unsupported";
  return env.permission === "denied" ? "denied" : null;
}

export const PUSH_BLOCK_TEXT: Record<Exclude<PushBlock, null>, string> = {
  "iphone-tab": "On an iPhone, notifications work only in the Evergro app on your home screen. Add it from Safari's Share menu, then turn them on there.",
  unsupported: "This browser cannot show notifications. Try Chrome, Edge or Firefox, or the Evergro app on your phone's home screen.",
  denied: "Notifications are blocked for Evergro in this browser's settings. Allow them there, then come back.",
};

// The card on Home: once, only in the installed app, only while the browser has not been asked
export const isPushPromptShown = (env: PushEnvironment, isDismissed: boolean): boolean =>
  env.isStandalone && env.isSupported && env.permission === "default" && !isDismissed;

export function getPushEnvironment(isStandalone: boolean): PushEnvironment {
  const isSupported = window.isSecureContext && "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
  return { userAgent: navigator.userAgent, isStandalone, isSupported, permission: isSupported ? Notification.permission : "unsupported" };
}

export function getKeyBytes(base64Url: string): Uint8Array<ArrayBuffer> {
  const base64 = (base64Url + "=".repeat((4 - (base64Url.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/");
  return Uint8Array.from(atob(base64), (char) => char.charCodeAt(0));
}

export async function getBrowserSubscription(): Promise<PushSubscription | null> {
  const registration = await navigator.serviceWorker.getRegistration("/portal");
  return (await registration?.pushManager.getSubscription()) ?? null;
}

// Asks the browser (a tap must come first), subscribes and saves this browser for this login. False when refused
export async function turnOnPush(publicKey: string): Promise<boolean> {
  if ((await Notification.requestPermission()) !== "granted") return false;
  const registration = await navigator.serviceWorker.ready;
  const subscription = await registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: getKeyBytes(publicKey) });
  await useSavePushSubscription().submit({ subscription: subscription.toJSON() });
  return true;
}

export async function turnOffPush(): Promise<void> {
  const subscription = await getBrowserSubscription();
  if (!subscription) return;
  await useDeletePushSubscription().submit({ endpoint: subscription.endpoint });
  await subscription.unsubscribe();
}
