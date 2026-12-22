// "Not now" on the Save your card prompt hides it on this device for a while (spec 071)
const KEY = "evergro-card-prompt-not-now";
export const HIDDEN_DAYS = 14;

export function isPromptSnoozed(now: number = Date.now()): boolean {
  try {
    const since = Number(localStorage.getItem(KEY));
    return since > 0 && now - since < HIDDEN_DAYS * 24 * 60 * 60 * 1000;
  } catch {
    return false;
  }
}

export function snoozePrompt(now: number = Date.now()): void {
  try {
    localStorage.setItem(KEY, String(now));
  } catch {
    // A private window may refuse storage; the card then shows again next time
  }
}
