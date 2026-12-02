import type { FoundPlace, PlaceSearch } from "./places";

// The place search box on the Desk maps (Address and Route Zone), in plain DOM with Desk's Bootstrap classes.
// The portal draws the same search with the Vue `PlaceSearchBox`; both use `PlaceSearch`.

export type DeskSearchOptions = {
  search: PlaceSearch;
  placeholder: string;
  onPlace: (place: FoundPlace) => void;
  onNotFound: () => void;
  // How long typing must pause before suggestions are asked for, in milliseconds
  delay?: number;
};

export function mountDeskSearch(container: HTMLElement, options: DeskSearchOptions) {
  container.classList.add("pm-search-box");
  container.innerHTML = `<input class="form-control pm-search" type="search" autocomplete="off"><div class="pm-suggestions dropdown-menu"></div>`;
  const input = container.querySelector("input") as HTMLInputElement;
  const list = container.querySelector(".pm-suggestions") as HTMLElement;
  input.placeholder = options.placeholder;
  input.setAttribute("aria-label", options.placeholder);
  let timer = 0;
  input.addEventListener("input", () => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => showSuggestions(input, list, options), options.delay ?? 250);
  });
  input.addEventListener("keydown", async (event) => {
    if (event.key !== "Enter") return;
    event.preventDefault();
    list.innerHTML = "";
    const place = await options.search.findPlace(input.value);
    if (place) options.onPlace(place);
    else options.onNotFound();
  });
}

async function showSuggestions(input: HTMLInputElement, list: HTMLElement, options: DeskSearchOptions) {
  const suggestions = await options.search.getSuggestions(input.value);
  list.innerHTML = "";
  suggestions.forEach((suggestion) => {
    const item = document.createElement("button");
    item.type = "button";
    item.className = "dropdown-item";
    item.textContent = suggestion.text;
    item.addEventListener("click", async () => {
      list.innerHTML = "";
      input.value = suggestion.text;
      const place = await options.search.getPlace(suggestion);
      if (place) options.onPlace(place);
    });
    list.appendChild(item);
  });
}
