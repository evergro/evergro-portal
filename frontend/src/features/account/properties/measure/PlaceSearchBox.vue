<script setup lang="ts">
import { onBeforeUnmount, ref } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import { SEARCH_UNAVAILABLE, type FoundPlace, type PlaceSearch, type PlaceSuggestion } from "@/services/measure/places";

// Find an address to jump the map to. Suggestions come from Google Places; Enter with no suggestion picked looks the text up.
const props = defineProps<{ search: PlaceSearch | null }>();
const emit = defineEmits<{ found: [place: FoundPlace] }>();

const text = ref("");
const suggestions = ref<PlaceSuggestion[]>([]);
const active = ref(-1);
const message = ref("");
let timer = 0;

function onInput() {
  message.value = "";
  window.clearTimeout(timer);
  timer = window.setTimeout(async () => {
    suggestions.value = (await props.search?.getSuggestions(text.value)) ?? [];
    active.value = -1;
  }, 250);
}

async function pick(suggestion?: PlaceSuggestion) {
  if (!props.search || !text.value.trim()) return;
  const chosen = suggestion ?? suggestions.value[active.value];
  suggestions.value = [];
  const place = chosen ? await props.search.getPlace(chosen) : await props.search.findPlace(text.value);
  if (!place) {
    // When Google refuses search, the map still works: the customer moves it by hand
    message.value = props.search.isAvailable ? "We could not find that address. Try the street and suburb." : SEARCH_UNAVAILABLE;
    return;
  }
  if (chosen) text.value = chosen.text;
  emit("found", place);
}

function move(step: number) {
  if (!suggestions.value.length) return;
  active.value = (active.value + step + suggestions.value.length) % suggestions.value.length;
}

onBeforeUnmount(() => window.clearTimeout(timer));
</script>

<template>
  <div class="relative w-full">
    <label for="measure-search" class="sr-only">Search for an address</label>
    <div class="flex min-h-11 items-center gap-2 rounded-xl bg-primary-soft px-3 focus-within:ring-3 focus-within:ring-primary/15">
      <AppIcon name="search" :size="18" class="shrink-0 text-primary/55" />
      <input
        id="measure-search"
        v-model="text"
        data-testid="measure-search"
        type="search"
        autocomplete="off"
        enterkeyhint="search"
        placeholder="Search for an address"
        role="combobox"
        aria-autocomplete="list"
        aria-controls="measure-suggestions"
        :aria-expanded="suggestions.length > 0"
        class="min-w-0 flex-1 border-0 bg-transparent p-0 text-base text-primary placeholder:text-primary/45 focus:ring-0 md:text-sm"
        @input="onInput"
        @keydown.down.prevent="move(1)"
        @keydown.up.prevent="move(-1)"
        @keydown.enter.prevent="pick()"
        @keydown.esc="suggestions = []"
      />
    </div>
    <ul v-if="suggestions.length" id="measure-suggestions" role="listbox" class="absolute inset-x-0 top-full z-20 mt-1 overflow-hidden rounded-xl border border-primary/10 bg-white shadow-xl">
      <li
        v-for="(suggestion, index) in suggestions"
        :key="suggestion.text"
        role="option"
        :aria-selected="index === active"
        class="cursor-pointer px-4 py-3 text-sm text-primary"
        :class="index === active ? 'bg-primary-soft' : 'hover:bg-primary-soft/60'"
        @mousedown.prevent="pick(suggestion)"
      >
        {{ suggestion.text }}
      </li>
    </ul>
    <p v-if="message" data-testid="measure-search-message" class="absolute inset-x-0 top-full z-20 mt-1 rounded-xl bg-white px-4 py-3 text-sm text-primary shadow-xl" role="status">{{ message }}</p>
  </div>
</template>
