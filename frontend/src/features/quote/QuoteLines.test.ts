import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import QuoteLines from "./QuoteLines.vue";
import type { SharedQuote, SharedQuoteLine } from "@/types";

const pair = { before: "/files/b.jpg", after: "/files/a.jpg", caption: "Cleared in one visit." };
const line = (id: string, beforeAfter: SharedQuoteLine["beforeAfter"], isOptional = false): SharedQuoteLine => ({ id, name: `Job ${id}`, description: "", qty: 1, amount: 100, isOptional, choice: null, isCounted: true, frequency: "once", beforeAfter });
const quote = (lines: SharedQuoteLine[]) => ({ kind: "once", status: "open", lines }) as unknown as SharedQuote;
const mountLines = (lines: SharedQuoteLine[]) => mount(QuoteLines, { props: { quote: quote(lines), modelValue: [] } });

describe("QuoteLines before and after", () => {
  it("shows the block only on a line whose item has a pair", () => {
    const wrapper = mountLines([line("1", pair), line("2", null), line("3", pair, true)]);
    expect(wrapper.findAll('[data-testid="quote-before-after"]')).toHaveLength(2);
  });

  it("builds alt text from the item name and the caption, and loads lazily with a size", () => {
    const [before, after] = mountLines([line("1", pair)]).findAll("img");
    expect(before.attributes("alt")).toBe("Before: Job 1. Cleared in one visit.");
    expect(after.attributes("alt")).toBe("After: Job 1. Cleared in one visit.");
    expect(before.attributes("loading")).toBe("lazy");
    expect(before.attributes("width")).toBe("480");
    expect(before.attributes("height")).toBe("320");
  });

  it("shows no block and no caption without a pair", () => {
    const wrapper = mountLines([line("1", null)]);
    expect(wrapper.find('[data-testid="quote-before-after"]').exists()).toBe(false);
    expect(wrapper.find("img").exists()).toBe(false);
  });
});
