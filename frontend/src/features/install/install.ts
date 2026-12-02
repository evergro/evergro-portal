// Adding Evergro to the phone's home screen (spec 036 Decision 2). Never asked on the first open, never when already
// installed, never on a computer. The count and the dismissal are kept on this device only.
export type InstallPlatform = "android" | "iphone" | null;

const VISITS_KEY = "evergro-install-visits";
const DISMISSED_KEY = "evergro-install-dismissed";

export function getInstallPlatform(userAgent: string, isStandalone: boolean): InstallPlatform {
  if (isStandalone) return null;
  if (/iPhone|iPad|iPod/.test(userAgent)) return "iphone";
  if (/Android/.test(userAgent)) return "android";
  return null;
}

export const isInstallShown = (platform: InstallPlatform, visits: number, isDismissed: boolean): boolean =>
  platform !== null && visits > 1 && !isDismissed;

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string): void {
  try {
    localStorage.setItem(key, value);
  } catch {
    // Private windows may refuse storage; the card then simply shows again next time
  }
}

// Counts this open of Home and answers whether the card shows
export function countVisitAndCheck(platform: InstallPlatform): boolean {
  const visits = Number(read(VISITS_KEY) ?? 0) + 1;
  write(VISITS_KEY, String(visits));
  return isInstallShown(platform, visits, read(DISMISSED_KEY) === "1");
}

export const dismissInstall = () => write(DISMISSED_KEY, "1");

export const isStandalone = (): boolean =>
  window.matchMedia?.("(display-mode: standalone)").matches || (navigator as Navigator & { standalone?: boolean }).standalone === true;

// Chrome on Android offers its own install prompt once; it is kept until the customer taps Add
interface InstallPromptEvent extends Event {
  prompt: () => Promise<void>;
}
let installPrompt: InstallPromptEvent | null = null;

export function listenForInstallPrompt(): void {
  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault();
    installPrompt = event as InstallPromptEvent;
  });
}

export async function showInstallPrompt(): Promise<boolean> {
  if (!installPrompt) return false;
  await installPrompt.prompt();
  installPrompt = null;
  return true;
}

export function registerServiceWorker(): void {
  if (!import.meta.env.PROD || !("serviceWorker" in navigator)) return;
  navigator.serviceWorker.register("/portal-sw.js", { scope: "/portal" }).catch(() => undefined);
}
