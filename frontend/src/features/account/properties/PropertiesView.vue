<script setup lang="ts">
import AppIcon from "@/components/AppIcon.vue";
import AsyncState from "@/components/AsyncState.vue";
import { useProperties } from "@/data/useProperties";
import PropertyPhoto from "./PropertyPhoto.vue";
import { getPlanFrequency, getPlanNeedingPayment, getStatusLabel, getStatusTone, splitAddress } from "./propertyText";

const properties = useProperties();
</script>

<template>
  <div class="mx-auto w-full max-w-4xl px-4 pt-6 md:px-8 md:pt-10 lg:max-w-5xl">
    <AsyncState :resource="properties" empty-text="No properties yet. Contact us to add one.">
      <!-- Phone and tablet: photo cards. Desktop: one wide row per property, photo on the left -->
      <ul class="grid gap-4 md:grid-cols-2 lg:grid-cols-1 lg:gap-5">
        <li v-for="property in properties.data" :key="property.id">
          <router-link
            :to="`/portal/account/properties/${encodeURIComponent(property.id)}`"
            data-testid="property-card"
            class="card-shadow group flex h-full flex-col overflow-hidden rounded-3xl border border-primary/6 bg-white focus-visible:ring-3 focus-visible:ring-primary/30 focus-visible:outline-none lg:flex-row"
          >
            <div class="relative overflow-hidden lg:w-80 lg:shrink-0">
              <PropertyPhoto :photo="property.photo" :address="property.address" class="h-40 transition duration-500 group-hover:scale-105 lg:h-full lg:min-h-52" />
              <div class="absolute bottom-3 left-3 flex flex-wrap gap-2 lg:hidden">
                <span v-if="property.plans.length" class="rounded-full bg-primary px-3 py-1 text-xs font-bold text-white">
                  {{ property.plans[0].name }}<template v-if="property.plans.length > 1"> +{{ property.plans.length - 1 }}</template>
                </span>
                <span v-if="getPlanNeedingPayment(property.plans)" class="rounded-full bg-red-50 px-3 py-1 text-xs font-bold text-red-700">
                  {{ getStatusLabel(getPlanNeedingPayment(property.plans)!.status) }}
                </span>
              </div>
            </div>

            <div class="flex flex-1 flex-col p-5 lg:flex-row lg:gap-10 lg:p-8">
              <div class="flex-1">
                <h2 class="font-extrabold text-primary lg:text-2xl lg:font-black lg:tracking-tight">
                  <span class="lg:block">{{ splitAddress(property.address).street }}</span><span class="lg:hidden">{{ splitAddress(property.address).area ? ", " : "" }}</span><span class="lg:mt-1 lg:block lg:text-base lg:font-semibold lg:tracking-normal lg:text-primary/60">{{ splitAddress(property.address).area }}</span>
                </h2>

                <!-- Desktop: every plan with how often and its status -->
                <ul v-if="property.plans.length" class="mt-6 hidden divide-y divide-primary/8 border-y border-primary/8 lg:block">
                  <li v-for="plan in property.plans" :key="plan.id" class="flex items-center gap-4 py-3 text-sm">
                    <span class="flex-1 font-bold text-primary">{{ plan.name }}</span>
                    <span v-if="getPlanFrequency(plan)" class="text-primary/65">{{ getPlanFrequency(plan) }}</span>
                    <span class="rounded-full px-2.5 py-1 text-xs font-bold" :class="getStatusTone(plan.status)">{{ getStatusLabel(plan.status) }}</span>
                  </li>
                </ul>
                <p v-else class="mt-6 hidden text-sm text-primary/60 lg:block">No plan on this property yet.</p>
              </div>

              <!-- Phone: the mockup's two boxes -->
              <div class="mt-4 grid grid-cols-2 gap-3 text-sm lg:hidden">
                <div class="rounded-2xl bg-primary-soft p-3">
                  <p class="text-xs text-primary/50">Plan</p>
                  <p class="mt-1 font-bold text-primary">{{ property.plans[0] ? (property.plans[0].frequency ?? property.plans[0].name) : "No plan" }}</p>
                </div>
                <div class="rounded-2xl bg-accent-soft p-3">
                  <p class="text-xs text-primary/50">Last visit</p>
                  <p class="mt-1 font-bold text-primary">{{ property.lastVisit ?? "No visits yet" }}</p>
                </div>
              </div>

              <div class="mt-4 flex items-end justify-end lg:mt-0 lg:w-44 lg:shrink-0 lg:flex-col lg:items-end lg:justify-between lg:text-right">
                <div class="hidden lg:block">
                  <p class="text-sm text-primary/55">Last visit</p>
                  <p class="mt-1 font-extrabold text-primary">{{ property.lastVisit ?? "No visits yet" }}</p>
                </div>
                <p class="flex items-center gap-1 text-sm font-bold text-primary">View property<AppIcon name="chevron" :size="16" class="transition group-hover:translate-x-0.5" /></p>
              </div>
            </div>
          </router-link>
        </li>
      </ul>
    </AsyncState>
  </div>
</template>
