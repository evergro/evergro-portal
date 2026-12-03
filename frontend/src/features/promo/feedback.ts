import { ref } from "vue";

// How long a visitor sees what happened (owner, 2026-12-02). One set of timings for every step of the offer, so no step
// jumps ahead before the visitor has seen the answer. Motion is switched off in CSS for people who ask for less of it
// (motion-reduce:), the wait stays, because reading is not motion.
export const ACKNOWLEDGE_MS = 700;
export const REPLY_MS = 1300;
export const MINIMUM_LOADING_MS = 800;

export const wait = (ms: number) => new Promise<void>((resolve) => window.setTimeout(resolve, ms));

// A server call that takes at least `ms`, also when it fails, so a fast answer is still seen
export async function withMinimumTime<T>(work: Promise<T>, ms = MINIMUM_LOADING_MS): Promise<T> {
  const started = Date.now();
  try {
    return await work;
  } finally {
    await wait(Math.max(0, ms - (Date.now() - started)));
  }
}

// "Got it" on the button of a step with no reply of its own, then on to the next step
export function useAcknowledge() {
  const isAcknowledged = ref(false);
  async function acknowledge(then: () => void, ms = ACKNOWLEDGE_MS) {
    if (isAcknowledged.value) return;
    isAcknowledged.value = true;
    await wait(ms);
    then();
  }
  return { isAcknowledged, acknowledge };
}

// The working-out moment before the waitlist: three lines tick in turn, and it lasts at least this long (spec 027)
export const WORKING_OUT_LINES = ["Checking your area", "Measuring your lawn", "Working out your price"];
export const WORKING_OUT_MS = 1800;
