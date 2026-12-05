import { afterEach, describe, expect, it, vi } from "vitest";
import { mountDeskSearch } from "./deskSearch";
import type { PlaceSearch } from "./places";

const FOUND = { location: { lat: -26.5, lng: 28.36 }, viewport: null };

function mount(search: Partial<PlaceSearch>) {
  const container = document.createElement("div");
  const onPlace = vi.fn();
  const onNotFound = vi.fn();
  mountDeskSearch(container, { search: search as PlaceSearch, placeholder: "Search for a place", onPlace, onNotFound, delay: 0 });
  return { container, input: container.querySelector("input")!, onPlace, onNotFound };
}

const pause = () => new Promise((resolve) => setTimeout(resolve, 5));

afterEach(() => vi.restoreAllMocks());

describe("the Desk search box", () => {
  it("says search is not available when Google refuses it, and raises no not-found alert", async () => {
    const { container, input, onNotFound } = mount({ findPlace: vi.fn().mockResolvedValue(null), isAvailable: false });
    const message = container.querySelector(".pm-search-message") as HTMLElement;
    expect(message.hidden).toBe(true);
    input.value = "Sky City";
    input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter" }));
    await pause();
    expect(message.hidden).toBe(false);
    expect(message.textContent).toBe("Search is not available right now");
    expect(onNotFound).not.toHaveBeenCalled();
  });

  it("is labelled with its placeholder", () => {
    const { input } = mount({});
    expect(input.placeholder).toBe("Search for a place");
    expect(input.getAttribute("aria-label")).toBe("Search for a place");
  });

  it("lists suggestions as the user types, and a picked one goes to the map", async () => {
    const getPlace = vi.fn().mockResolvedValue(FOUND);
    const { container, input, onPlace } = mount({ getSuggestions: vi.fn().mockResolvedValue([{ text: "Heidelberg, Gauteng", prediction: {} }]), getPlace });
    input.value = "Heidel";
    input.dispatchEvent(new Event("input"));
    await pause();
    const item = container.querySelector(".dropdown-item") as HTMLButtonElement;
    expect(item.textContent).toBe("Heidelberg, Gauteng");
    item.click();
    await pause();
    expect(onPlace).toHaveBeenCalledWith(FOUND);
    expect(input.value).toBe("Heidelberg, Gauteng");
    expect(container.querySelectorAll(".dropdown-item")).toHaveLength(0);
  });

  it("closes the list when the box loses focus, and Enter stops suggestions still on their way", async () => {
    const getSuggestions = vi.fn().mockResolvedValue([{ text: "Heidelberg, Gauteng", prediction: {} }]);
    const { container, input } = mount({ getSuggestions, findPlace: vi.fn().mockResolvedValue(null), isAvailable: true });
    input.value = "Heidel";
    input.dispatchEvent(new Event("input"));
    await pause();
    input.dispatchEvent(new Event("blur"));
    expect(container.querySelectorAll(".dropdown-item")).toHaveLength(0);
    input.dispatchEvent(new Event("input"));
    input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter" }));
    await pause();
    expect(container.querySelectorAll(".dropdown-item")).toHaveLength(0);
  });

  it("finds the typed text on Enter, and says so when nothing is found", async () => {
    const findPlace = vi.fn().mockResolvedValueOnce(FOUND).mockResolvedValueOnce(null);
    const { input, onPlace, onNotFound } = mount({ findPlace, isAvailable: true });
    input.value = "Sky City";
    input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter" }));
    await pause();
    expect(onPlace).toHaveBeenCalledWith(FOUND);
    input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter" }));
    await pause();
    expect(onNotFound).toHaveBeenCalledTimes(1);
  });

  it("lists our own results at once, and Enter takes the first without asking Google", async () => {
    const pick = vi.fn();
    const findPlace = vi.fn();
    const getSuggestions = vi.fn().mockResolvedValue([{ text: "Sky City, Gauteng", prediction: {} }]);
    const container = document.createElement("div");
    mountDeskSearch(container, { search: { findPlace, getSuggestions } as unknown as PlaceSearch, placeholder: "Search", onPlace: vi.fn(), onNotFound: vi.fn(), delay: 0, getLocalResults: () => [{ text: "Sky City North", pick }] });
    const input = container.querySelector("input")!;
    const texts = () => [...container.querySelectorAll(".dropdown-item")].map((item) => item.textContent);
    input.value = "sky";
    input.dispatchEvent(new Event("input"));
    expect(texts()).toEqual(["Sky City North"]);
    await pause();
    expect(texts()).toEqual(["Sky City North", "Sky City, Gauteng"]);
    input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter" }));
    await pause();
    expect(pick).toHaveBeenCalledOnce();
    expect(findPlace).not.toHaveBeenCalled();
  });
});
