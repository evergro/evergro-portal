import { mount, RouterLinkStub } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { computed, ref } from "vue";

vi.mock("@/data/useCustomers", () => ({ useIsByTransfer: () => computed(() => true) }));
vi.mock("@/data/usePayments", () => ({ usePaymentMethod: () => ({ fetched: true, data: null, loading: false, error: null }) }));
vi.mock("@/data/useBillingDay", () => ({
  useBillingDay: () => ({ data: null }),
  useUpdateBillingDay: () => ({ loading: false, error: ref(null).value, submit: vi.fn() }),
  getTomorrow: () => "2026-12-23",
  getNextBillingDate: vi.fn(),
  getBillingDayFromDate: vi.fn(),
  describeBillingDay: vi.fn(),
}));

import PaymentsView from "./PaymentsView.vue";

describe("a customer who pays by EFT", () => {
  it("is told of no card on Your payments", () => {
    const view = mount(PaymentsView, {
      global: { stubs: { RouterLink: RouterLinkStub, ThumbPage: { template: "<div><slot /></div>" }, AppCard: { template: "<div><slot /></div>" }, ListRow: { props: ["label"], template: "<p>{{ label }}</p>" } } },
    });
    expect(view.text()).not.toMatch(/card/i);
    expect(view.text()).toContain("Transactions");
    expect(view.text()).toContain("EFT");
  });
});
