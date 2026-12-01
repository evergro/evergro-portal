<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import { loadGoogleMaps } from "@/data/useGoogleMaps";
import { useSetPropertyLocation } from "@/data/useProperties";
import type { Property } from "@/types";
import { formatArea, getBandText, hasEnoughCorners } from "./lawnText";

// The pin is where the property is. The lawn is the corners the customer taps on the satellite view.
// The area comes from Google's geometry library and the band from the server, never from here.
const props = defineProps<{ property: Property }>();
const emit = defineEmits<{ saved: [property: Property] }>();
const save = useSetPropertyLocation();
const mapElement = ref<HTMLElement>();
const isEditing = ref(false);
const isLoading = ref(false);
const error = ref("");
const area = ref(0);
const corners = ref(0);

let maps: any;
let map: any;
let pin: any;
let lawn: any;
const DEFAULT_CENTRE = { lat: -26.2, lng: 28.05 };

const canSave = computed(() => hasEnoughCorners(corners.value) && !save.loading);

async function startEditing() {
  isEditing.value = true;
  isLoading.value = true;
  error.value = "";
  try {
    maps = await loadGoogleMaps();
    await nextTick();
    await drawMap();
  } catch (failure) {
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "The map could not load. Please try again.";
  } finally {
    isLoading.value = false;
  }
}

async function drawMap() {
  const centre = await getCentre();
  map = new maps.Map(mapElement.value, { center: centre, zoom: props.property.latitude ? 20 : 18, mapTypeId: "satellite", tilt: 0, streetViewControl: false, fullscreenControl: false, mapTypeControl: false });
  pin = new maps.Marker({ map, position: centre, draggable: true, title: "Your property" });
  lawn = new maps.Polygon({ map, paths: [], editable: true, fillColor: "#1f7a4d", fillOpacity: 0.35, strokeColor: "#e6d800", strokeWeight: 2 });
  corners.value = 0;
  area.value = 0;
  map.addListener("click", (event: any) => {
    lawn.getPath().push(event.latLng);
    update();
  });
  const path = lawn.getPath();
  ["insert_at", "remove_at", "set_at"].forEach((name) => path.addListener(name, update));
}

async function getCentre() {
  if (props.property.latitude && props.property.longitude) return { lat: props.property.latitude, lng: props.property.longitude };
  const found = await new maps.Geocoder().geocode({ address: props.property.address }).catch(() => null);
  return found?.results?.[0]?.geometry?.location?.toJSON() ?? DEFAULT_CENTRE;
}

function update() {
  const path = lawn.getPath();
  corners.value = path.getLength();
  area.value = hasEnoughCorners(corners.value) ? maps.geometry.spherical.computeArea(path) : 0;
}

function undo() {
  const path = lawn.getPath();
  if (path.getLength()) path.pop();
}

function clear() {
  lawn.getPath().clear();
}

async function submit() {
  const position = pin.getPosition();
  try {
    const saved = await save.submit({ property_id: props.property.id, latitude: position.lat(), longitude: position.lng(), lawn_area: area.value });
    isEditing.value = false;
    if (saved) emit("saved", saved);
  } catch (failure) {
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "Something went wrong. Please try again.";
  }
}

onBeforeUnmount(() => (map = pin = lawn = null));
</script>

<template>
  <AppCard data-testid="lawn-map">
    <div class="flex items-center justify-between gap-3">
      <h2 class="text-base font-extrabold text-primary lg:text-lg">Lawn and pin</h2>
      <button v-if="!isEditing" type="button" class="flex min-h-11 items-center gap-1.5 rounded-xl px-3 text-sm font-bold text-primary hover:bg-primary-soft" data-testid="lawn-edit" @click="startEditing">
        <AppIcon name="edit" :size="16" />{{ property.lawnArea ? "Change" : "Measure" }}
      </button>
    </div>
    <dl v-if="!isEditing" class="mt-3 grid grid-cols-2 gap-3 text-sm">
      <div><dt class="text-xs font-bold tracking-widest text-primary/45 uppercase">Lawn</dt><dd data-testid="lawn-area" class="mt-1 font-extrabold text-primary">{{ formatArea(property.lawnArea) }}</dd></div>
      <div><dt class="text-xs font-bold tracking-widest text-primary/45 uppercase">Size band</dt><dd data-testid="lawn-band" class="mt-1 font-extrabold text-primary">{{ getBandText(property.areaBand) }}</dd></div>
    </dl>
    <div v-else class="mt-3">
      <p class="text-xs leading-5 text-primary/65">Drag the pin to your property. Then tap the corners of your lawn on the map, one after another.</p>
      <div ref="mapElement" data-testid="lawn-canvas" class="mt-3 h-72 w-full overflow-hidden rounded-2xl bg-primary-soft" />
      <p v-if="isLoading" class="mt-2 text-xs text-primary/55">Loading the map…</p>
      <p class="mt-2 text-sm font-extrabold text-primary" data-testid="lawn-live-area">{{ hasEnoughCorners(corners) ? formatArea(area) : `${corners} of 3 corners` }}</p>
      <span class="mt-1 block text-xs font-semibold text-red-700" role="alert">{{ error }}</span>
      <div class="mt-3 grid grid-cols-2 gap-3">
        <AppButton variant="secondary" @click="undo">Undo corner</AppButton>
        <AppButton variant="secondary" @click="clear">Start again</AppButton>
      </div>
      <div class="mt-3 grid grid-cols-2 gap-3">
        <AppButton variant="secondary" :disabled="save.loading" @click="isEditing = false">Cancel</AppButton>
        <AppButton :disabled="!canSave" data-testid="lawn-save" @click="submit">{{ save.loading ? "Saving…" : "Save lawn" }}</AppButton>
      </div>
    </div>
  </AppCard>
</template>
