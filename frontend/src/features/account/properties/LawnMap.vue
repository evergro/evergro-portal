<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import { loadGoogleMaps } from "@/data/useGoogleMaps";
import { useSetPropertyLocation } from "@/data/useProperties";
import type { LatLng, Property } from "@/types";
import { formatArea, getBandText, hasEnoughCorners, MINIMUM_CORNERS } from "./lawnText";

// The pin is where the property is. The lawn is the corners the customer taps on the satellite view.
// The area comes from Google's geometry library and the band from the server, never from here.
const props = defineProps<{ property: Property }>();
const emit = defineEmits<{ saved: [property: Property]; editing: [isEditing: boolean] }>();
const save = useSetPropertyLocation();
const mapElement = ref<HTMLElement>();
const isEditing = ref(false);
const isLoading = ref(false);
const error = ref("");
const area = ref(0);
const corners = ref(0);
const hasMovedPin = ref(false);

let maps: any;
let map: any;
let pin: any;
let lawn: any;
let path: any;
const DEFAULT_CENTRE = { lat: -26.2, lng: 28.05 };

// 1 place the pin, 2 tap the corners, 3 save
const step = computed(() => (hasEnoughCorners(corners.value) ? 3 : hasMovedPin.value || corners.value > 0 || props.property.latitude ? 2 : 1));
const steps = [
  { title: "Place the pin", hint: "Drag the pin onto your property." },
  { title: "Tap the corners", hint: "Tap each corner of your lawn on the map, one after another." },
  { title: "Save", hint: "Looks right? Save your lawn." },
];
const liveText = computed(() => (hasEnoughCorners(corners.value) ? formatArea(area.value) : `${corners.value} of ${MINIMUM_CORNERS} corners`));
const canSave = computed(() => hasEnoughCorners(corners.value) && !save.loading);

function setEditing(value: boolean) {
  isEditing.value = value;
  emit("editing", value);
}

async function startEditing() {
  setEditing(true);
  isLoading.value = true;
  error.value = "";
  hasMovedPin.value = false;
  try {
    maps = await loadGoogleMaps();
    await nextTick();
    await drawMap();
  } catch (failure) {
    // The cause (a rejected key, a blocked script) is in the console for staff. The customer gets a plain line.
    console.error("Lawn map failed to load", failure);
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "The map could not load. Please try again.";
  } finally {
    isLoading.value = false;
  }
}

// Google's colours are set in code, so they are read from the brand variables rather than written here
const getBrandColour = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

async function drawMap() {
  const centre = await getCentre();
  map = new maps.Map(mapElement.value, { center: centre, zoom: props.property.latitude ? 20 : 18, mapTypeId: "satellite", tilt: 0, streetViewControl: false, fullscreenControl: false, mapTypeControl: false, gestureHandling: "greedy" });
  pin = new maps.Marker({ map, position: centre, draggable: true, title: "Your property" });
  pin.addListener("dragend", () => (hasMovedPin.value = true));
  // A polygon made with plain corner lists keeps its own path, which getPath() returns. An empty `paths: []` has none
  // and an MVCArray passed in breaks Google's polygon code, so the path is read back from the polygon.
  lawn = new maps.Polygon({ map, paths: [props.property.lawnOutline ?? []], editable: true, fillColor: getBrandColour("--color-primary"), fillOpacity: 0.35, strokeColor: getBrandColour("--color-accent"), strokeWeight: 3 });
  path = lawn.getPath();
  map.addListener("click", (event: any) => path.push(event.latLng));
  ["insert_at", "remove_at", "set_at"].forEach((name) => path.addListener(name, update));
  update();
}

async function getCentre() {
  if (props.property.latitude && props.property.longitude) return { lat: props.property.latitude, lng: props.property.longitude };
  const found = await new maps.Geocoder().geocode({ address: props.property.address }).catch(() => null);
  return found?.results?.[0]?.geometry?.location?.toJSON() ?? DEFAULT_CENTRE;
}

function update() {
  corners.value = path.getLength();
  area.value = hasEnoughCorners(corners.value) ? maps.geometry.spherical.computeArea(path) : 0;
}

function undo() {
  if (path.getLength()) path.pop();
}

function clear() {
  path.clear();
}

async function submit() {
  const position = pin.getPosition();
  const outline = path.getArray().map((point: any) => ({ lat: point.lat(), lng: point.lng() }));
  try {
    const saved = await save.submit({ property_id: props.property.id, latitude: position.lat(), longitude: position.lng(), lawn_area: area.value, outline });
    setEditing(false);
    if (saved) emit("saved", saved);
  } catch (failure) {
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "Something went wrong. Please try again.";
  }
}

// Google calls this when it refuses the key. The reason is logged for staff by useGoogleMaps.
function onKeyRejected() {
  error.value = "The map is not available right now. Please contact us.";
  isLoading.value = false;
}
onMounted(() => window.addEventListener("maps-key-rejected", onKeyRejected));
onBeforeUnmount(() => {
  window.removeEventListener("maps-key-rejected", onKeyRejected);
  map = pin = lawn = path = null;
});
</script>

<template>
  <AppCard data-testid="lawn-map">
    <div class="flex items-center justify-between gap-3">
      <h2 class="text-base font-extrabold text-primary lg:text-lg">Lawn and pin</h2>
      <button v-if="!isEditing" type="button" class="flex min-h-11 items-center gap-1.5 rounded-xl px-3 text-sm font-bold text-primary hover:bg-primary-soft" data-testid="lawn-edit" @click="startEditing">
        <AppIcon name="edit" :size="16" />{{ property.lawnArea ? "Change" : "Measure" }}
      </button>
    </div>

    <dl v-if="!isEditing" class="mt-3 grid grid-cols-2 gap-3">
      <div class="rounded-2xl bg-primary-soft p-4">
        <dt class="text-xs font-bold tracking-widest text-primary/50 uppercase">Lawn</dt>
        <dd data-testid="lawn-area" class="mt-1 text-lg font-black text-primary">{{ formatArea(property.lawnArea) }}</dd>
      </div>
      <div class="rounded-2xl bg-primary-soft p-4">
        <dt class="text-xs font-bold tracking-widest text-primary/50 uppercase">Size band</dt>
        <dd data-testid="lawn-band" class="mt-1 text-lg leading-tight font-black text-primary">{{ getBandText(property.areaBand) }}</dd>
      </div>
    </dl>

    <div v-else class="mt-4">
      <ol class="grid grid-cols-3 gap-2" aria-label="Steps">
        <li v-for="(item, index) in steps" :key="item.title" class="flex flex-col items-center gap-1.5 text-center" :aria-current="step === index + 1 ? 'step' : undefined">
          <span class="grid size-8 place-items-center rounded-full text-sm font-black transition" :class="step > index + 1 ? 'bg-primary text-white' : step === index + 1 ? 'bg-accent text-primary ring-4 ring-accent/30' : 'bg-primary-soft text-primary/50'">
            <AppIcon v-if="step > index + 1" name="check" :size="16" /><template v-else>{{ index + 1 }}</template>
          </span>
          <span class="text-xs leading-tight font-bold" :class="step === index + 1 ? 'text-primary' : 'text-primary/55'">{{ item.title }}</span>
        </li>
      </ol>
      <p class="mt-3 text-center text-sm text-primary/70" data-testid="lawn-hint">{{ steps[step - 1].hint }}</p>

      <div class="relative mt-3">
        <div ref="mapElement" data-testid="lawn-canvas" class="h-[26rem] w-full overflow-hidden rounded-2xl bg-primary-soft lg:h-[32rem]" />
        <p class="pointer-events-none absolute top-3 left-3 rounded-full bg-primary px-3.5 py-1.5 text-sm font-extrabold text-white shadow-lg" data-testid="lawn-live-area">{{ liveText }}</p>
        <p v-if="isLoading" class="absolute inset-0 grid place-items-center rounded-2xl bg-primary-soft text-sm font-semibold text-primary/60">Loading the map…</p>
      </div>
      <p class="mt-2 min-h-5 text-sm font-semibold text-red-700" role="alert">{{ error }}</p>

      <div class="mt-1 grid grid-cols-2 gap-3">
        <AppButton variant="secondary" :disabled="!corners" data-testid="lawn-undo" @click="undo"><AppIcon name="undo" :size="16" />Undo last corner</AppButton>
        <AppButton variant="secondary" :disabled="!corners" data-testid="lawn-clear" @click="clear"><AppIcon name="trash" :size="16" />Clear all</AppButton>
      </div>
      <div class="mt-3 grid grid-cols-2 gap-3">
        <AppButton variant="secondary" :disabled="save.loading" @click="setEditing(false)">Cancel</AppButton>
        <AppButton :disabled="!canSave" data-testid="lawn-save" @click="submit">{{ save.loading ? "Saving…" : "Save lawn" }}</AppButton>
      </div>
    </div>
  </AppCard>
</template>
