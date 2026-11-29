<script setup lang="ts">
import AppIcon from "@/components/AppIcon.vue";
import AsyncState from "@/components/AsyncState.vue";
import { useProperties } from "@/data/useProperties";
import PropertyPhoto from "./PropertyPhoto.vue";

const properties = useProperties();
</script>

<template>
  <div class="mx-auto w-full max-w-4xl px-4 pt-6 md:px-8 md:pt-10">
    <AsyncState :resource="properties" empty-text="No properties yet. Contact us to add one.">
      <div class="grid gap-4 md:grid-cols-2">
        <router-link
          v-for="property in properties.data"
          :key="property.id"
          :to="`/portal/account/properties/${encodeURIComponent(property.id)}`"
          data-testid="property-card"
          class="card-shadow group overflow-hidden rounded-3xl border border-primary/6 bg-white"
        >
          <div class="relative overflow-hidden">
            <PropertyPhoto :photo="property.photo" :address="property.address" class="h-40 transition duration-500 group-hover:scale-105" />
            <span v-if="property.plans.length" class="absolute bottom-3 left-3 rounded-full bg-primary px-3 py-1 text-xs font-bold text-white">
              {{ property.plans[0].name }}<template v-if="property.plans.length > 1"> +{{ property.plans.length - 1 }}</template>
            </span>
          </div>
          <div class="p-5">
            <p class="font-extrabold text-primary">{{ property.address }}</p>
            <div class="mt-4 grid grid-cols-2 gap-3 text-sm">
              <div class="rounded-2xl bg-primary-soft p-3">
                <p class="text-xs text-primary/50">Plan</p>
                <p class="mt-1 font-bold text-primary">{{ property.plans[0]?.frequency ?? (property.plans.length ? property.plans[0].name : "No plan") }}</p>
              </div>
              <div class="rounded-2xl bg-accent-soft p-3">
                <p class="text-xs text-primary/50">Last visit</p>
                <p class="mt-1 font-bold text-primary">{{ property.lastVisit ?? "No visits yet" }}</p>
              </div>
            </div>
            <p class="mt-4 flex items-center justify-end gap-1 text-sm font-bold text-primary">View property<AppIcon name="chevron" :size="16" /></p>
          </div>
        </router-link>
      </div>
    </AsyncState>
  </div>
</template>
