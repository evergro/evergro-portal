import { describe, expect, it, vi } from "vitest";
import worker from "../../../public/portal-sw.js?raw";

async function activate(names: string[]) {
  const listeners: Record<string, (event: { waitUntil: (work: Promise<unknown>) => void }) => void> = {};
  const self = { addEventListener: (type: string, listener: (typeof listeners)[string]) => (listeners[type] = listener), clients: { claim: vi.fn() } };
  const caches = { keys: async () => names, delete: vi.fn(async () => true) };
  new Function("self", "caches", worker)(self, caches);
  let work: Promise<unknown> = Promise.resolve();
  listeners.activate({ waitUntil: (promise) => (work = promise) });
  await work;
  return caches.delete.mock.calls.flat();
}

describe("the service worker's clean-up", () => {
  it("deletes the portal's old caches and no other app's cache on the same address", async () => {
    const deleted = await activate(["evergro-shell-v0", "evergro-shell-v1", "evergro-team-abc123", "workbox-precache-other"]);
    expect(deleted).toEqual(["evergro-shell-v0"]);
  });
});
