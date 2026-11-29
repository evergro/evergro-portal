import { describe, expect, it } from "vitest";
import { shallowRef } from "vue";
import { getOldestUnpaidInvoice } from "@/data/usePayments";
import type { Transaction } from "@/types";
import { useCheckoutFrame } from "./useCheckoutFrame";

function setup() {
  const contentWindow = {} as Window;
  // shallowRef, like a template ref to an element, which Vue never wraps in a proxy
  const frame = shallowRef({ contentWindow } as HTMLIFrameElement);
  const state = useCheckoutFrame(frame);
  const send = (data: unknown, overrides: Partial<MessageEvent> = {}) =>
    state.onMessage({ data, origin: window.location.origin, source: contentWindow, ...overrides } as MessageEvent);
  return { ...state, send };
}

describe("useCheckoutFrame", () => {
  it("follows the height, the popup and the result the checkout posts", () => {
    const { height, isOverlayOpen, isPaid, send } = setup();
    send({ source: "paystack-checkout", type: "height", height: 1234 });
    send({ source: "paystack-checkout", type: "overlay", open: true });
    expect([height.value, isOverlayOpen.value]).toEqual([1234, true]);
    send({ source: "paystack-checkout", type: "overlay", open: false });
    send({ source: "paystack-checkout", type: "result", status: "paid", reference: "PSLOG-1" });
    expect([isOverlayOpen.value, isPaid.value]).toEqual([false, true]);
  });

  it("ignores another origin, another window and other messages", () => {
    const { isPaid, send } = setup();
    const paid = { source: "paystack-checkout", type: "result", status: "paid", reference: "x" };
    send(paid, { origin: "https://evil.example" });
    send(paid, { source: {} as Window });
    send({ ...paid, source: "something-else" });
    expect(isPaid.value).toBe(false);
  });
});

describe("getOldestUnpaidInvoice", () => {
  const row = (id: string, status: Transaction["status"], type: Transaction["type"] = "Invoice"): Transaction => ({
    id,
    date: "",
    amount: 1,
    status,
    type,
  });

  it("picks the last unpaid invoice of a newest-first list", () => {
    expect(getOldestUnpaidInvoice([row("new", "Due"), row("pay", "Paid", "Payment"), row("old", "Overdue"), row("paid", "Paid")])).toBe("old");
  });

  it("is undefined when everything is paid", () => {
    expect(getOldestUnpaidInvoice([row("paid", "Paid")])).toBeUndefined();
  });
});
