import { SEARCH_UNAVAILABLE, type FoundPlace, type PlaceSearch } from "./places";

// The place search box on the Desk maps (Address and Route Zone), in plain DOM with Desk's Bootstrap classes.
// The portal draws the same search with the Vue `PlaceSearchBox`; both use `PlaceSearch`.

// A result from data the screen already holds: listed before Google's, and picking it costs nothing
export type LocalResult = { text: string; pick: () => void };

export type DeskSearchOptions = {
  getLocalResults?: (text: string) => LocalResult[];
  search: PlaceSearch;
  placeholder: string;
  onPlace: (place: FoundPlace) => void;
  onNotFound: () => void;
  // Desk's __(), so the refused-search line is translated like the rest of the form
  translate?: (text: string) => string;
  // How long typing must pause before suggestions are asked for, in milliseconds
  delay?: number;
};

export function mountDeskSearch(container: HTMLElement, options: DeskSearchOptions) {
  container.classList.add("pm-search-box");
  container.innerHTML = `<input class="form-control pm-search" type="search" autocomplete="off"><div class="pm-suggestions dropdown-menu"></div><p class="pm-search-message text-muted small" role="status" hidden></p>`;
  const input = container.querySelector("input") as HTMLInputElement;
  const list = container.querySelector(".pm-suggestions") as HTMLElement;
  const message = container.querySelector(".pm-search-message") as HTMLElement;
  message.textContent = (options.translate ?? ((text) => text))(SEARCH_UNAVAILABLE);
  input.placeholder = options.placeholder;
  input.setAttribute("aria-label", options.placeholder);
  let timer = 0;
  input.addEventListener("input", () => {
    window.clearTimeout(timer);
    showResults(list, getLocalItems(input, list, options));
    timer = window.setTimeout(() => showSuggestions(input, list, options), options.delay ?? 250);
  });
  // Leaving the box closes the list; a suggestion keeps the focus on mousedown, so picking one still works
  input.addEventListener("blur", () => {
    window.clearTimeout(timer);
    list.innerHTML = "";
  });
  input.addEventListener("keydown", async (event) => {
    if (event.key !== "Enter") return;
    event.preventDefault();
    // Suggestions still on their way would open the list again over the map
    window.clearTimeout(timer);
    list.innerHTML = "";
    const local = options.getLocalResults?.(input.value)[0];
    if (local) return local.pick();
    const place = await options.search.findPlace(input.value);
    message.hidden = options.search.isAvailable;
    if (place) options.onPlace(place);
    else if (options.search.isAvailable) options.onNotFound();
  });
}

type Item = { text: string; choose: () => void };

function getLocalItems(input: HTMLInputElement, list: HTMLElement, options: DeskSearchOptions): Item[] {
  return (options.getLocalResults?.(input.value) ?? []).map((result) => ({
    text: result.text,
    choose: () => {
      list.innerHTML = "";
      input.value = result.text;
      result.pick();
    },
  }));
}

async function showSuggestions(input: HTMLInputElement, list: HTMLElement, options: DeskSearchOptions) {
  const suggestions = await options.search.getSuggestions(input.value);
  const remote = suggestions.map((suggestion) => ({
    text: suggestion.text,
    choose: async () => {
      list.innerHTML = "";
      input.value = suggestion.text;
      const place = await options.search.getPlace(suggestion);
      if (place) options.onPlace(place);
    },
  }));
  showResults(list, [...getLocalItems(input, list, options), ...remote]);
}

function showResults(list: HTMLElement, items: Item[]) {
  list.replaceChildren(
    ...items.map(({ text, choose }) => {
      const item = document.createElement("button");
      item.type = "button";
      item.className = "dropdown-item";
      item.textContent = text;
      item.addEventListener("mousedown", (event) => event.preventDefault());
      item.addEventListener("click", choose);
      return item;
    }),
  );
}
