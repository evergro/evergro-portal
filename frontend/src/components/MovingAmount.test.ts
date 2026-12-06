import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import MovingAmount from "./MovingAmount.vue";

const format = (amount: number) => `R${amount}`;
const setReducedMotion = (matches: boolean) => vi.stubGlobal("matchMedia", () => ({ matches }));

describe("MovingAmount", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["requestAnimationFrame", "cancelAnimationFrame", "performance"] });
    setReducedMotion(false);
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("shows the first amount at once, with no colour", () => {
    const wrapper = mount(MovingAmount, { props: { amount: 1000, format } });
    expect(wrapper.text()).toBe("R1000");
    expect(wrapper.attributes("data-moving")).toBeUndefined();
  });

  it.each([
    [1500, "up", "text-emerald-600"],
    [500, "down", "text-red-600"],
  ])("counts to %i, coloured while it moves, then its own colour", async (target, direction, colour) => {
    const wrapper = mount(MovingAmount, { props: { amount: 1000, format } });
    await wrapper.setProps({ amount: target });
    await vi.advanceTimersByTimeAsync(200);
    const midway = Number(wrapper.text().slice(1));
    expect(midway).toBeGreaterThan(Math.min(1000, target));
    expect(midway).toBeLessThan(Math.max(1000, target));
    expect(Number.isInteger(midway)).toBe(true);
    expect(wrapper.attributes("data-moving")).toBe(direction);
    expect(wrapper.classes()).toContain(colour);
    await vi.advanceTimersByTimeAsync(600);
    expect(wrapper.text()).toBe(`R${target}`);
    expect(wrapper.attributes("data-moving")).toBeUndefined();
    expect(wrapper.classes()).not.toContain(colour);
  });

  it("changes direction from where it is when the amount changes again mid-count", async () => {
    const wrapper = mount(MovingAmount, { props: { amount: 1000, format } });
    await wrapper.setProps({ amount: 2000 });
    await vi.advanceTimersByTimeAsync(200);
    await wrapper.setProps({ amount: 1000 });
    expect(wrapper.attributes("data-moving")).toBe("down");
    await vi.advanceTimersByTimeAsync(800);
    expect(wrapper.text()).toBe("R1000");
  });

  it("changes at once with reduced motion", async () => {
    setReducedMotion(true);
    const wrapper = mount(MovingAmount, { props: { amount: 1000, format } });
    await wrapper.setProps({ amount: 2442.4 });
    expect(wrapper.text()).toBe("R2442.4");
    expect(wrapper.attributes("data-moving")).toBeUndefined();
  });
});
