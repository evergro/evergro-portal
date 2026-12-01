<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { loadGoogleMaps } from "@/data/useGoogleMaps";
import { useProperty, useSetPropertyLocation } from "@/data/useProperties";
import { KEY_REJECTED_EVENT } from "@/services/measure/loader";
import { MeasureEditor, type EditorState } from "@/services/measure/editor";
import { PlaceSearch, type FoundPlace } from "@/services/measure/places";
import { getCentre, type LatLngLiteral } from "@/services/measure/shapes";
import MeasureToolbar from "./MeasureToolbar.vue";
import PlaceSearchBox from "./PlaceSearchBox.vue";

// Full screen: the map with a slim bar on top and the tools at the bottom. Verified measurements open read only.
const route = useRoute();
const router = useRouter();
const propertyId = computed(() => String(route.params.id));
const resource = useProperty(propertyId);
const save = useSetPropertyLocation();
const mapElement = ref<HTMLElement>();
const editor = shallowRef<MeasureEditor | null>(null);
const search = shallowRef<PlaceSearch | null>(null);
const state = ref<EditorState | null>(null);
const error = ref("");
const isLoading = ref(true);

const property = computed(() => resource.data);
const isVerified = computed(() => Boolean(property.value?.isLawnVerified));
const backPath = computed(() => `/portal/account/properties/${propertyId.value}`);
const DEFAULT_CENTRE = { lat: -26.2, lng: 28.05 };

watch(property, (value) => value && !editor.value && start(), { immediate: true });

async function start() {
  try {
    const maps = await loadGoogleMaps();
    await nextTick();
    search.value = new PlaceSearch(maps);
    const centre = await getStartCentre();
    const shapes = property.value!.lawnShapes;
    const pin = property.value!.latitude ? { lat: property.value!.latitude, lng: property.value!.longitude! } : isVerified.value ? null : centre;
    editor.value = new MeasureEditor(maps, mapElement.value!, { centre, shapes, pin, isReadOnly: isVerified.value, onChange: (next) => (state.value = next) });
  } catch (failure) {
    // The cause (a rejected key, a blocked script) is in the console for staff. The customer gets a plain line.
    console.error("The measuring map failed to load", failure);
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "The map could not load. Please try again.";
  } finally {
    isLoading.value = false;
  }
}

async function getStartCentre(): Promise<LatLngLiteral> {
  const value = property.value!;
  if (value.latitude && value.longitude) return { lat: value.latitude, lng: value.longitude };
  if (value.lawnShapes.length) return getCentre(value.lawnShapes[0].path);
  return (await search.value!.findPlace(value.address))?.location ?? DEFAULT_CENTRE;
}

function goTo(place: FoundPlace) {
  editor.value?.goTo(place.location, place.viewport);
}

async function submit() {
  const current = editor.value;
  if (!current) return;
  current.finish();
  const shapes = current.getShapes();
  const pin = current.getPin() ?? getCentre(shapes[0].path);
  try {
    await save.submit({ property_id: propertyId.value, latitude: pin.lat, longitude: pin.lng, shapes });
    router.replace({ path: backPath.value, query: { saved: "lawn" } });
  } catch (failure) {
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "Something went wrong. Please try again.";
  }
}

function onKey(event: KeyboardEvent) {
  if (editor.value?.handleKey(event)) event.preventDefault();
}

function onKeyRejected() {
  error.value = "The map is not available right now. Please contact us.";
  isLoading.value = false;
}

onMounted(() => {
  window.addEventListener("keydown", onKey);
  window.addEventListener(KEY_REJECTED_EVENT, onKeyRejected);
});
onBeforeUnmount(() => {
  window.removeEventListener("keydown", onKey);
  window.removeEventListener(KEY_REJECTED_EVENT, onKeyRejected);
  editor.value?.destroy();
});
</script>

<template>
  <div class="fixed inset-0 flex flex-col bg-primary" data-testid="measure-screen">
    <header class="z-10 flex flex-wrap items-center gap-x-3 gap-y-2 bg-white px-3 pt-[max(env(safe-area-inset-top),0.5rem)] pb-2 shadow-sm md:flex-nowrap md:px-5 md:py-2.5">
      <router-link :to="backPath" class="grid size-11 shrink-0 place-items-center rounded-xl text-primary hover:bg-primary-soft" aria-label="Close">
        <AppIcon name="close" :size="22" />
      </router-link>
      <h1 class="min-w-0 flex-1 truncate text-base font-extrabold text-primary md:flex-none md:text-lg">{{ isVerified ? "Your measurement" : "Measure your lawn" }}</h1>
      <div v-if="!isVerified" class="order-last w-full md:order-none md:ml-auto md:max-w-md">
        <PlaceSearchBox :search="search" @found="goTo" />
      </div>
    </header>

    <main class="relative flex-1">
      <div ref="mapElement" data-testid="measure-map" class="absolute inset-0 bg-primary-soft" />
      <p v-if="isLoading" class="absolute inset-0 grid place-items-center bg-primary-soft text-sm font-semibold text-primary/60">Loading the map…</p>
      <p v-if="error" role="alert" class="absolute inset-x-3 top-3 z-10 rounded-2xl bg-white px-4 py-3 text-sm font-semibold text-red-700 shadow-lg md:inset-x-auto md:left-1/2 md:-translate-x-1/2">{{ error }}</p>
    </main>

    <MeasureToolbar
      v-if="state"
      :state="state"
      :is-verified="isVerified"
      :is-saving="save.loading"
      @type="(type) => editor?.setType(type)"
      @undo="editor?.undo()"
      @finish="editor?.finish()"
      @delete="editor?.deleteSelected()"
      @save="submit"
    />
  </div>
</template>
