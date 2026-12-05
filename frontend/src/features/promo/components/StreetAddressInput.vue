<script setup lang="ts">
import { onBeforeUnmount, ref, shallowRef } from "vue";
import { fetchGuestMapKey } from "@/data/useOfferFlow";
import type { FoundAddress } from "@/services/measure/address";
import { loadGoogleMaps } from "@/services/measure/loader";
import { GAUTENG_BIAS, PlaceSearch, type PlaceSuggestion } from "@/services/measure/places";

// Street address with Google suggestions in South Africa (spec 047). A pick fills the whole address; without Google
// it is a plain input and nothing shows (Decision 5).
const street = defineModel<string>({ required: true });
const props = defineProps<{ inputClass: string }>();
const emit = defineEmits<{ picked: [address: FoundAddress]; typed: [] }>();

const field = ref<HTMLInputElement>();
const search = shallowRef<PlaceSearch | null>(null);
// Shallow: a Vue proxy round a Google prediction breaks its methods
const suggestions = shallowRef<PlaceSuggestion[]>([]);
const active = ref(-1);
let isLoading = false;
let timer = 0;

// Google loads on the first focus, so a visitor who never uses the field never loads it (Decision 4)
async function onFocus() {
  // On a phone the field moves to the top of the step, so the list sits above the keyboard (Decision 9)
  if (window.matchMedia?.("(max-width: 767px)").matches) field.value?.scrollIntoView({ block: "start", behavior: "smooth" });
  if (search.value || isLoading) return;
  isLoading = true;
  try {
    search.value = new PlaceSearch(await loadGoogleMaps(fetchGuestMapKey));
    // What was typed while Google loaded still gets its suggestions
    if (document.activeElement === field.value) suggest();
  } catch (failure) {
    console.error("Address suggestions are off: Google Maps did not load", failure);
  } finally {
    isLoading = false;
  }
}

function onInput() {
  emit("typed");
  suggest();
}

function suggest() {
  window.clearTimeout(timer);
  timer = window.setTimeout(async () => {
    const text = street.value;
    // Our crews work in Gauteng, so nearby streets come first (spec 048 Decision 13)
    const found = (await search.value?.getSuggestions(text, GAUTENG_BIAS)) ?? [];
    // An answer to older text is dropped, so a slow reply never shows the wrong list
    if (text !== street.value) return;
    suggestions.value = found.slice(0, 5);
    active.value = -1;
    place();
  }, 250);
}

async function pick(suggestion?: PlaceSuggestion) {
  const chosen = suggestion ?? suggestions.value[active.value];
  if (!chosen || !search.value) return;
  suggestions.value = [];
  const address = await search.value.getAddress(chosen);
  if (address) emit("picked", address);
}

function onEnter(event: KeyboardEvent) {
  // Enter picks the highlighted row; with none, Enter submits the form as before
  if (active.value < 0 || !suggestions.value.length) return;
  event.preventDefault();
  pick();
}

function move(step: number) {
  if (!suggestions.value.length) return;
  active.value = (active.value + step + suggestions.value.length) % suggestions.value.length;
}

// The list opens on the side with more visible room, which on a phone is above the field when the keyboard is up
// (the visual viewport shrinks, the layout does not), and scrolls inside itself when even that is short (Decision 9)
const placement = ref({ isAbove: false, maxHeight: 320 });
function place() {
  const box = field.value?.getBoundingClientRect();
  if (!box) return;
  const view = window.visualViewport;
  const scroller = getScrollParent(field.value!)?.getBoundingClientRect();
  const top = Math.max(view?.offsetTop ?? 0, scroller?.top ?? 0);
  const bottom = Math.min((view?.offsetTop ?? 0) + (view?.height ?? window.innerHeight), scroller?.bottom ?? Infinity);
  const below = bottom - box.bottom - 12;
  const above = box.top - top - 12;
  const isAbove = below < 240 && above > below;
  placement.value = { isAbove, maxHeight: Math.max(Math.min(isAbove ? above : below, 320), 120) };
}

// The step's own scroll area clips the list, so its edges count as the edges of the room
function getScrollParent(element: HTMLElement): HTMLElement | null {
  for (let parent = element.parentElement; parent; parent = parent.parentElement) {
    if (/auto|scroll/.test(getComputedStyle(parent).overflowY)) return parent;
  }
  return null;
}

function close() {
  window.clearTimeout(timer);
  suggestions.value = [];
}

// A tap on a row can blur the field on some phones before the click lands, so the list closes a moment later
const closeSoon = () => window.setTimeout(close, 200);

window.visualViewport?.addEventListener("resize", place);
onBeforeUnmount(() => {
  window.clearTimeout(timer);
  window.visualViewport?.removeEventListener("resize", place);
});
</script>

<template>
  <div class="relative">
    <input
      id="offer-street"
      ref="field"
      v-model="street"
      data-testid="offer-street"
      autocomplete="address-line1"
      enterkeyhint="next"
      role="combobox"
      aria-autocomplete="list"
      aria-controls="offer-street-suggestions"
      :aria-expanded="suggestions.length > 0"
      :aria-activedescendant="active >= 0 ? `offer-street-suggestion-${active}` : undefined"
      :class="props.inputClass"
      placeholder="14 Watervalspruit Street"
      @focus="onFocus"
      @input="onInput"
      @blur="closeSoon"
      @keydown.down.prevent="move(1)"
      @keydown.up.prevent="move(-1)"
      @keydown.enter="onEnter"
      @keydown.esc="close"
    />
    <ul v-if="suggestions.length" id="offer-street-suggestions" role="listbox" data-testid="offer-street-suggestions" :class="placement.isAbove ? 'bottom-full mb-1.5' : 'top-full mt-1.5'"
      :style="{ maxHeight: `${placement.maxHeight}px` }"
      class="absolute inset-x-0 z-30 overflow-y-auto overscroll-contain rounded-2xl bg-white py-1 font-normal text-primary shadow-xl shadow-black/30">
      <li
        v-for="(suggestion, index) in suggestions"
        :id="`offer-street-suggestion-${index}`"
        :key="suggestion.text"
        role="option"
        data-testid="offer-street-suggestion"
        :aria-selected="index === active"
        class="flex min-h-11 cursor-pointer items-center px-4 py-2 text-base leading-snug"
        :class="index === active ? 'bg-primary-soft' : 'hover:bg-primary-soft/60'"
        @mousedown.prevent
        @click="pick(suggestion)"
      >
        {{ suggestion.text }}
      </li>
    </ul>
  </div>
</template>
