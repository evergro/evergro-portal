import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import VisitHoldCard from "@/components/VisitHoldCard.vue";
import type { Visit } from "@/types";
import { getVisitLabel } from "./visitStatus";

const stubs = { "router-link": { template: "<a><slot /></a>" } };
const show = (hold: "active" | "passed") => mount(VisitHoldCard, { props: { hold }, global: { stubs } });

describe("a held visit", () => {
  it("reads On hold, not Upcoming", () => {
    expect(getVisitLabel({ status: "Upcoming", hold: "active" } as Visit)).toBe("On hold");
    expect(getVisitLabel({ status: "Upcoming", hold: null } as Visit)).toBe("Upcoming");
  });

  it("offers payment only while the hold lasts", () => {
    expect(show("active").find('[data-testid="visit-hold-pay"]').exists()).toBe(true);
    expect(show("passed").find('[data-testid="visit-hold-pay"]').exists()).toBe(false);
  });
});
