<script setup lang="ts">
import MapCrosshair from "@/components/MapCrosshair.vue";
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from "vue";
import { useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import MeasureToolbar from "@/features/account/properties/measure/MeasureToolbar.vue";
import PlaceSearchBox from "@/features/account/properties/measure/PlaceSearchBox.vue";
import { fetchGuestMapKey, fetchServiceArea } from "@/data/useOfferFlow";
import { MeasureEditor, type EditorState } from "@/services/measure/editor";
import { KEY_REJECTED_EVENT, loadGoogleMaps } from "@/services/measure/loader";
import { PlaceSearch, type FoundPlace } from "@/services/measure/places";
import { loadWhenVisible } from "@/services/measure/sharedMap";
import { getCentre } from "@/services/measure/shapes";
import JourneyProgress from "./components/JourneyProgress.vue";
import StepSpinner from "./components/StepSpinner.vue";
import { ACKNOWLEDGE_MS, wait } from "./feedback";
import { getJourneyProgress, offerStep, usePromoFlow } from "./usePromoFlow";

// The property measure editor, for a guest: the same map, tools and areas as Account > My properties (spec 025)
const router = useRouter();
const { state } = usePromoFlow();
const mapElement = ref<HTMLElement>();
const editor = shallowRef<MeasureEditor | null>(null);
const search = shallowRef<PlaceSearch | null>(null);
const editorState = ref<EditorState | null>(null);
const error = ref("");
const isLoading = ref(true);
const isTapToAdd = window.matchMedia?.("(pointer: fine)").matches ?? true;
const DEFAULT_CENTRE = { lat: -26.2, lng: 28.05 };

onMounted(async () => {
  window.addEventListener(KEY_REJECTED_EVENT, onKeyRejected);
  try {
    const maps = await loadWhenVisible(mapElement.value!, () => loadGoogleMaps(fetchGuestMapKey));
    if (!maps) return;
    search.value = new PlaceSearch(maps);
    // A place picked on the address step already gave the pin (spec 047)
    const found = state.shapes.length || state.pin ? null : await search.value.findPlace(`${state.street}, ${state.suburb}`);
    const centre = state.pin ?? (state.shapes.length ? getCentre(state.shapes[0].path) : (found?.location ?? DEFAULT_CENTRE));
    // Left the step while looking: the map now belongs to the next screen
    if (!mapElement.value) return;
    editor.value = new MeasureEditor(maps, mapElement.value!, { centre, shapes: state.shapes, pin: state.pin ?? centre, isTapToAdd, onChange: (next) => (editorState.value = next) });
  } catch (failure) {
    console.error("The measuring map failed to load", failure);
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "The map could not load. Please try again.";
  } finally {
    isLoading.value = false;
  }
});
onBeforeUnmount(() => {
  window.removeEventListener(KEY_REJECTED_EVENT, onKeyRejected);
  editor.value?.destroy();
});

function onKeyRejected() {
  error.value = "The map is not working right now. Please try again later, or contact us and we will measure your lawn for you.";
  isLoading.value = false;
}

const goTo = (place: FoundPlace) => editor.value?.goTo(place.location, place.viewport);

const isMoving = ref(false);

// The how-to card at the top of the map; closed, it stays closed for this visit (spec 048 Decision 12)
const isHelpShown = computed(() => !state.isMapHelpClosed && !isMoving.value && !error.value);
const helpLines = [
  "Pick Grass, Paving or Garden beds in the bar below.",
  isTapToAdd ? "Click the map at each corner of the area." : "Move the map so the cross sits on a corner, then tap Add point. Do it for each corner.",
  isTapToAdd ? "Click the first corner again, or Finish, to close the shape." : "Tap Finish to close the shape. Draw your lawn first, then the rest.",
];

async function next() {
  if (isMoving.value) return;
  const current = editor.value;
  if (!current) return;
  current.finish();
  const shapes = current.getShapes();
  if (!shapes.some((shape) => shape.type === "grass")) {
    error.value = "Draw your lawn first: pick Grass, then add its corners.";
    return;
  }
  state.shapes = shapes;
  state.pin = current.getPin() ?? getCentre(shapes[0].path);
  error.value = "";
  // The visitor sees that the drawing was taken before the price starts to load
  isMoving.value = true;
  try {
    const [area] = await Promise.all([fetchServiceArea(state.pin), wait(ACKNOWLEDGE_MS)]);
    state.isWaitlisted = !area.isServed;
    // Everyone leaves their details next; the price or the waitlist comes after (spec 048 Decision 4)
    router.push(offerStep("details"));
  } catch (failure) {
    isMoving.value = false;
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "We could not check your area. Please try again.";
  }
}
</script>

<template>
  <div class="fixed inset-0 flex flex-col bg-primary" data-testid="offer-measure">
    <JourneyProgress :progress="getJourneyProgress('measure', state.questionCount)" class="absolute inset-x-0 top-0 z-20 !rounded-none !bg-primary/15" />
    <header class="z-10 flex flex-wrap items-center gap-x-3 gap-y-2 bg-white px-3 pt-[max(env(safe-area-inset-top),0.5rem)] pb-2 shadow-sm md:flex-nowrap md:px-5 md:py-2.5">
      <router-link :to="offerStep('questions')" class="grid size-11 shrink-0 place-items-center rounded-xl text-primary hover:bg-primary-soft" aria-label="Back"><AppIcon name="back" :size="22" /></router-link>
      <h1 class="min-w-0 flex-1 truncate text-base font-extrabold text-primary md:flex-none md:text-lg">Draw your lawn</h1>
      <div class="order-last w-full md:order-none md:ml-auto md:max-w-md"><PlaceSearchBox :search="search" @found="goTo" /></div>
    </header>
    <main class="relative flex-1">
      <div ref="mapElement" class="absolute inset-0 bg-primary-soft" data-testid="measure-map" />
      <MapCrosshair v-if="editorState?.isCrosshairShown" data-testid="measure-crosshair" />
      <p v-if="isLoading" class="absolute inset-0 grid place-items-center bg-primary-soft text-sm font-semibold text-primary/60"><span class="flex items-center gap-3"><StepSpinner />Loading the map…</span></p>
      <!-- One column over the top of the map, so the help, a message and the buttons never cover each other -->
      <div class="pointer-events-none absolute inset-x-3 top-3 z-10 flex flex-col items-start gap-2 md:max-w-md">
        <!-- How to measure (spec 048 Decision 12). Every visitor gets all three types: what they draw decides what is priced -->
        <section v-if="editorState && isHelpShown" class="pointer-events-auto w-full rounded-2xl bg-white p-4 text-primary shadow-lg" aria-labelledby="measure-help-title" data-testid="measure-help">
          <div class="flex items-start justify-between gap-3">
            <h2 id="measure-help-title" class="text-base font-black">How to measure</h2>
            <button type="button" class="-mt-2 -mr-2 grid size-11 shrink-0 place-items-center rounded-full hover:bg-primary-soft" aria-label="Close the help" data-testid="measure-help-close" @click="state.isMapHelpClosed = true"><AppIcon name="close" :size="18" /></button>
          </div>
          <ol class="mt-1 space-y-1.5 text-sm leading-5">
            <li v-for="(line, index) in helpLines" :key="line" class="flex gap-2.5"><span class="grid size-5 shrink-0 place-items-center rounded-full bg-accent text-xs font-black">{{ index + 1 }}</span>{{ line }}</li>
          </ol>
        </section>
        <p v-if="isMoving" role="status" class="pointer-events-auto flex w-full items-center justify-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-extrabold text-primary shadow-lg" data-testid="measure-got-it"><StepSpinner />Got it…</p>
        <p v-if="error" role="alert" class="pointer-events-auto w-full rounded-2xl bg-white px-4 py-3 text-sm font-semibold text-red-700 shadow-lg" data-testid="measure-error">{{ error }}</p>
        <div v-if="editorState" class="pointer-events-auto flex gap-2">
          <button type="button" data-testid="measure-move-pin" class="flex min-h-11 items-center gap-2 rounded-2xl bg-white px-4 text-sm font-extrabold text-primary shadow-lg" :aria-pressed="editorState.isPinMovable" @click="editor?.setPinMovable(!editorState.isPinMovable)">
            <AppIcon :name="editorState.isPinMovable ? 'check' : 'pin'" :size="18" />{{ editorState.isPinMovable ? "Done" : "Move pin" }}
          </button>
          <button v-if="!isHelpShown" type="button" class="grid size-11 place-items-center rounded-2xl bg-white text-base font-black text-primary shadow-lg" aria-label="How to measure" data-testid="measure-help-open" @click="state.isMapHelpClosed = false">?</button>
        </div>
      </div>
    </main>
    <MeasureToolbar v-if="editorState" :state="editorState" :is-verified="false" :is-saving="false" :is-tap-to-add="isTapToAdd" @type="(type) => editor?.setType(type)" @add="editor?.addCentrePoint()" @undo="editor?.undo()" @finish="editor?.finish()" @delete="editor?.deleteSelected()" @select="(index) => editor?.select(index)" @save="next" />
  </div>
</template>
