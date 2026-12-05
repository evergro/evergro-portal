// Places Google already found, kept in this browser so the same lookup is not paid for twice (spec 051 decision 9).
// Google's terms allow 30 days, so an entry is dated when written, never refreshed on reading, and deleted after that.
// Storage can be full, blocked or missing: then every lookup simply goes to Google.

const PREFIX = "evergro-place:";
const KEEP_MILLISECONDS = 30 * 24 * 60 * 60 * 1000;

type Entry = { at: number; value: unknown };

export function readPlace<Value>(key: string): Value | null {
  try {
    const entry = JSON.parse(localStorage.getItem(PREFIX + key) ?? "null") as Entry | null;
    if (entry && Date.now() - entry.at < KEEP_MILLISECONDS) return entry.value as Value;
    if (entry) localStorage.removeItem(PREFIX + key);
  } catch {
    // Unreadable: look it up again
  }
  return null;
}

export function writePlace(key: string, value: unknown) {
  try {
    localStorage.setItem(PREFIX + key, JSON.stringify({ at: Date.now(), value }));
  } catch {
    // Not remembered
  }
}

export function dropExpiredPlaces() {
  try {
    Object.keys(localStorage)
      .filter((key) => key.startsWith(PREFIX))
      .forEach((key) => readPlace(key.slice(PREFIX.length)));
  } catch {
    // Storage is blocked, so there is nothing kept
  }
}
