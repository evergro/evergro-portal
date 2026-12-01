<script setup lang="ts">
import { computed } from "vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import { MEASURE_PALETTE } from "@/services/measure/palette";
import type { Property } from "@/types";
import { formatArea, getBandText } from "./lawnText";

// The measurement at a glance. Measuring itself opens full screen (MeasureView), with its own URL.
const props = defineProps<{ property: Property }>();
const hasShapes = computed(() => props.property.lawnShapes.length > 0);
const action = computed(() => (props.property.isLawnVerified ? "View" : hasShapes.value || props.property.lawnArea ? "Change" : "Measure"));
const tiles = computed(() => [
  { label: "Grass", area: props.property.lawnArea, swatch: MEASURE_PALETTE.grass.fill, testId: "lawn-area" },
  { label: "Paving", area: props.property.pavingArea, swatch: MEASURE_PALETTE.paving.fill, testId: "paving-area" },
  { label: "Garden beds", area: props.property.bedsArea, swatch: MEASURE_PALETTE.beds.fill, testId: "beds-area" },
]);
</script>

<template>
  <AppCard data-testid="lawn-map">
    <div class="flex items-center justify-between gap-3">
      <h2 class="text-base font-extrabold text-primary lg:text-lg">Lawn and paving</h2>
      <router-link
        :to="`/portal/account/properties/${property.id}/measure`"
        class="flex min-h-11 items-center gap-1.5 rounded-xl px-3 text-sm font-bold text-primary hover:bg-primary-soft"
        data-testid="lawn-edit"
      >
        <AppIcon :name="property.isLawnVerified ? 'map' : 'edit'" :size="16" />{{ action }}
      </router-link>
    </div>

    <dl class="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3">
      <div v-for="tile in tiles" :key="tile.label" class="rounded-2xl bg-primary-soft p-4">
        <dt class="flex items-center gap-2 text-xs font-bold text-primary/60"><span class="size-3 rounded-sm" :style="{ background: tile.swatch }" aria-hidden="true" />{{ tile.label }}</dt>
        <!-- Nothing measured reads as a quiet note, not a figure -->
        <dd :data-testid="tile.testId" class="mt-1 text-primary" :class="tile.area ? 'text-lg font-black' : 'text-sm font-semibold text-primary/60'">{{ formatArea(tile.area) }}</dd>
      </div>
      <div v-if="property.isBandPricing" class="col-span-2 rounded-2xl bg-primary-soft p-4">
        <dt class="text-xs font-bold text-primary/60">Size band</dt>
        <dd data-testid="lawn-band" class="mt-1 text-lg leading-tight font-black text-primary">{{ getBandText(property.areaBand) }}</dd>
      </div>
    </dl>
    <p v-if="property.isLawnVerified" class="mt-3 flex items-center gap-2 text-sm font-semibold text-primary" data-testid="lawn-verified">
      <AppIcon name="shield" :size="16" />Verified by Evergro
    </p>
  </AppCard>
</template>
