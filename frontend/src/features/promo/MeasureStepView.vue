<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, shallowRef } from "vue";
import { useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import MeasureToolbar from "@/features/account/properties/measure/MeasureToolbar.vue";
import PlaceSearchBox from "@/features/account/properties/measure/PlaceSearchBox.vue";
import { fetchGuestMapKey, fetchServiceArea } from "@/data/useOfferFlow";
import { MeasureEditor, type EditorState } from "@/services/measure/editor";
import { KEY_REJECTED_EVENT, loadGoogleMaps } from "@/services/measure/loader";
import { PlaceSearch, type FoundPlace } from "@/services/measure/places";
import { getCentre } from "@/services/measure/shapes";
import JourneyProgress from "./components/JourneyProgress.vue";
import StepSpinner from "./components/StepSpinner.vue";
import { ACKNOWLEDGE_MS, wait } from "./feedback";
import { getJourneyProgress, getStepAfterMeasure, offerStep, usePromoFlow } from "./usePromoFlow";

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
  try {
    const maps = await loadGoogleMaps(fetchGuestMapKey);
    await nextTick();
    search.value = new PlaceSearch(maps);
    const found = state.shapes.length ? null : await search.value.findPlace(`${state.street}, ${state.suburb}`);
    const centre = state.pin ?? (state.shapes.length ? getCentre(state.shapes[0].path) : (found?.location ?? DEFAULT_CENTRE));
    editor.value = new MeasureEditor(maps, mapElement.value!, { centre, shapes: state.shapes, pin: state.pin ?? centre, isTapToAdd, onChange: (next) => (editorState.value = next) });
  } catch (failure) {
    console.error("The measuring map failed to load", failure);
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "The map could not load. Please try again.";
  } finally {
    isLoading.value = false;
  }
  window.addEventListener(KEY_REJECTED_EVENT, onKeyRejected);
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
    router.push(offerStep(getStepAfterMeasure(area.isServed)));
  } catch (failure) {
    isMoving.value = false;
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "We could not check your area. Please try again.";
  }
}
</script>

<template>
  <div class="fixed inset-0 flex flex-col bg-primary" data-testid="offer-measure">
    <JourneyProgress :progress="getJourneyProgress('measure', 0.5)" class="absolute inset-x-0 top-0 z-20 !rounded-none !bg-primary/15" />
    <header class="z-10 flex flex-wrap items-center gap-x-3 gap-y-2 bg-white px-3 pt-[max(env(safe-area-inset-top),0.5rem)] pb-2 shadow-sm md:flex-nowrap md:px-5 md:py-2.5">
      <router-link :to="offerStep('questions')" class="grid size-11 shrink-0 place-items-center rounded-xl text-primary hover:bg-primary-soft" aria-label="Back"><AppIcon name="back" :size="22" /></router-link>
      <h1 class="min-w-0 flex-1 truncate text-base font-extrabold text-primary md:flex-none md:text-lg">Draw your lawn</h1>
      <div class="order-last w-full md:order-none md:ml-auto md:max-w-md"><PlaceSearchBox :search="search" @found="goTo" /></div>
    </header>
    <main class="relative flex-1">
      <div ref="mapElement" class="absolute inset-0 bg-primary-soft" data-testid="measure-map" />
      <div v-if="editorState?.isCrosshairShown" class="pointer-events-none absolute top-1/2 left-1/2 z-[1] size-11 -translate-x-1/2 -translate-y-1/2" aria-hidden="true">
        <span class="absolute inset-0 rounded-full border-[3px] border-white shadow-[0_0_0_1.5px_rgb(7_59_36/0.55)]" />
      </div>
      <button v-if="editorState" type="button" data-testid="measure-move-pin" class="absolute top-3 left-3 flex min-h-11 items-center gap-2 rounded-2xl bg-white px-4 text-sm font-extrabold text-primary shadow-lg" :aria-pressed="editorState.isPinMovable" @click="editor?.setPinMovable(!editorState.isPinMovable)">
        <AppIcon :name="editorState.isPinMovable ? 'check' : 'pin'" :size="18" />{{ editorState.isPinMovable ? "Done" : "Move pin" }}
      </button>
      <p v-if="isLoading" class="absolute inset-0 grid place-items-center bg-primary-soft text-sm font-semibold text-primary/60"><span class="flex items-center gap-3"><StepSpinner />Loading the map…</span></p>
      <p v-if="isMoving" role="status" class="absolute inset-x-3 top-16 z-20 flex items-center justify-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-extrabold text-primary shadow-lg md:inset-x-auto md:left-1/2 md:-translate-x-1/2" data-testid="measure-got-it"><StepSpinner />Got it…</p>
      <!-- Every visitor gets all three types: what they draw decides what is priced, so no question asks (spec 026) -->
      <p v-if="editorState && !error && !isMoving && !editorState.shapes.length && !editorState.drawing" class="pointer-events-none absolute inset-x-3 top-16 z-10 rounded-2xl bg-white/95 px-4 py-3 text-sm font-semibold text-primary shadow-lg md:inset-x-auto md:left-1/2 md:-translate-x-1/2" data-testid="measure-intro">Draw your lawn. Add paving and garden beds if you want us to look after them.</p>
      <p v-if="error" role="alert" class="absolute inset-x-3 top-16 z-10 rounded-2xl bg-white px-4 py-3 text-sm font-semibold text-red-700 shadow-lg md:inset-x-auto md:left-1/2 md:-translate-x-1/2" data-testid="measure-error">{{ error }}</p>
    </main>
    <MeasureToolbar v-if="editorState" :state="editorState" :is-verified="false" :is-saving="false" :is-tap-to-add="isTapToAdd" @type="(type) => editor?.setType(type)" @add="editor?.addCentrePoint()" @undo="editor?.undo()" @finish="editor?.finish()" @delete="editor?.deleteSelected()" @save="next" />
  </div>
</template>
