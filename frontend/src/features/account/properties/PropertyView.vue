<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import AsyncState from "@/components/AsyncState.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import ToastMessage from "@/components/ToastMessage.vue";
import { useProperty } from "@/data/useProperties";
import type { Property, PropertyPlan } from "@/types";
import PlanActions from "../plan/PlanActions.vue";
import AccessNotes from "./AccessNotes.vue";
import LawnMap from "./LawnMap.vue";
import PropertyPhoto from "./PropertyPhoto.vue";
import PropertyPrice from "./PropertyPrice.vue";
import { getPlanFrequency, getStatusLabel, getStatusTone, splitAddress } from "./propertyText";

const route = useRoute();
const router = useRouter();
const resource = useProperty(() => String(route.params.id));
const property = computed(() => resource.data);
const address = computed(() => splitAddress(property.value?.address ?? ""));
// Someone else's property and a missing one look the same: not found
const isNotFound = computed(() => (resource.error as { exc_type?: string } | null)?.exc_type === "DoesNotExistError");
const toast = ref("");

function saved(saved: Property, message = "Access notes saved") {
  resource.setData(saved);
  toast.value = message;
  window.setTimeout(() => (toast.value = ""), 2000);
}

// A package plan has a row for the package and one for each add-on: the actions show once for the subscription
function isFirstOfSubscription(plan: PropertyPlan) {
  return property.value?.plans.find((row) => row.subscription === plan.subscription)?.id === plan.id;
}

async function reloaded(message: string) {
  await resource.reload();
  toast.value = message;
  window.setTimeout(() => (toast.value = ""), 2500);
}

function started(property: Property) {
  saved(property, "Your plan is booked");
  router.replace({ query: {} });
}

// The measuring screen comes back with ?saved=lawn; say so once and tidy the URL
if (route.query.saved === "lawn") {
  toast.value = "Lawn saved";
  window.setTimeout(() => (toast.value = ""), 2000);
  router.replace({ query: {} });
}
</script>

<template>
  <ThumbPage max-width="max-w-xl lg:max-w-6xl">
    <p v-if="isNotFound" class="py-10 text-center text-sm font-bold text-primary/50">We couldn’t find that property.</p>
    <AsyncState v-else :resource="resource" empty-text="We couldn’t find that property.">
      <!-- Phone: one column. Desktop: the garden across the top, plans on the left, notes beside them -->
      <div v-if="property" class="grid gap-5 lg:grid-cols-[minmax(0,1fr)_22rem] lg:gap-x-12 lg:gap-y-8" data-testid="property-detail">
        <header class="card-shadow overflow-hidden rounded-3xl border border-primary/6 bg-white lg:col-span-2 lg:overflow-visible lg:border-0 lg:bg-transparent lg:shadow-none">
          <PropertyPhoto :photo="property.photo" :address="property.address" class="h-44 md:h-56 lg:h-80 lg:rounded-3xl" />
          <div class="p-5 lg:flex lg:items-end lg:justify-between lg:gap-8 lg:px-0 lg:pt-7 lg:pb-0">
            <h1 class="text-xl font-black text-primary lg:text-[2.5rem] lg:leading-tight lg:tracking-tight">
              {{ address.street }}<span class="lg:hidden">{{ address.area ? ", " : "" }}</span>
              <span class="lg:mt-1 lg:block lg:text-lg lg:font-semibold lg:tracking-normal lg:text-primary/60">{{ address.area }}</span>
            </h1>
            <p class="mt-2 flex shrink-0 items-center gap-2 text-sm text-primary/65 lg:mt-0 lg:text-base">
              <AppIcon name="calendar" :size="16" />
              {{ property.lastVisit ? `Last visit ${property.lastVisit}` : "No visits yet" }}
            </p>
          </div>
        </header>

        <section class="card-shadow rounded-3xl border border-primary/6 bg-white p-5 md:p-6 lg:self-start" :aria-labelledby="property.offer?.isVerified ? 'price-heading' : 'plans-heading'">
          <h2 v-if="!property.offer?.isVerified" id="plans-heading" class="text-base font-extrabold text-primary lg:text-lg">{{ property.plans.length === 1 ? "Your plan" : "Your plans" }}</h2>
          <ul v-if="property.plans.length" class="mt-3 divide-y divide-primary/8">
            <li v-for="plan in property.plans" :key="plan.id" data-testid="property-plan" class="flex flex-wrap items-center gap-x-4 gap-y-1 py-4 last:pb-0">
              <div class="min-w-0 flex-1">
                <p class="font-extrabold text-primary lg:text-lg">{{ plan.name }}</p>
                <p v-if="getPlanFrequency(plan)" class="mt-0.5 flex items-center gap-1.5 text-sm text-primary/65">
                  <AppIcon name="clock" :size="14" />{{ getPlanFrequency(plan) }}
                </p>
              </div>
              <span class="rounded-full px-3 py-1 text-xs font-bold" :class="getStatusTone(plan.status)">{{ getStatusLabel(plan.status) }}</span>
              <PlanActions v-if="isFirstOfSubscription(plan)" :plan="plan" :property-id="property.id" class="w-full" @changed="reloaded" />
            </li>
          </ul>
          <PropertyPrice v-else-if="property.offer?.isVerified" :property="property" :offer="property.offer" class="mt-1" @started="started" />
          <div v-else-if="property.offer && property.lawnArea" data-testid="price-waiting" class="mt-3">
            <p class="text-lg font-black text-primary">Your price is on its way</p>
            <p class="mt-1 text-sm leading-6 text-primary/65">We check your drawing within a working day, then show your price here.</p>
          </div>
          <div v-else data-testid="property-plan" class="mt-3">
            <p class="text-lg font-black text-primary">No plan on this property</p>
            <p class="mt-1 text-sm leading-6 text-primary/65">
              Want us to look after this property? <router-link to="/portal/support" class="font-bold text-primary underline">Contact us</router-link>.
            </p>
          </div>
        </section>

        <aside class="space-y-4 lg:sticky lg:top-8 lg:self-start">
          <AccessNotes :property="property" @saved="saved" />
          <LawnMap :property="property" />
        </aside>
      </div>
    </AsyncState>
    <ToastMessage :message="toast" />
  </ThumbPage>
</template>
