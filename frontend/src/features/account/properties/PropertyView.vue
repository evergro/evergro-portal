<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import AsyncState from "@/components/AsyncState.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import { useProperty } from "@/data/useProperties";
import PropertyPhoto from "./PropertyPhoto.vue";

const route = useRoute();
const resource = useProperty(() => String(route.params.id));
const property = computed(() => resource.data);
// Someone else's property and a missing one look the same: not found
const isNotFound = computed(() => (resource.error as { exc_type?: string } | null)?.exc_type === "DoesNotExistError");
</script>

<template>
  <ThumbPage>
    <p v-if="isNotFound" class="py-10 text-center text-sm font-bold text-primary/50">We couldn’t find that property.</p>
    <AsyncState v-else :resource="resource" empty-text="We couldn’t find that property.">
      <div v-if="property" class="space-y-5" data-testid="property-detail">
        <AppCard class="overflow-hidden !p-0">
          <PropertyPhoto :photo="property.photo" :address="property.address" class="h-44" />
          <div class="p-5">
            <p class="text-xl font-black text-primary">{{ property.address }}</p>
            <p class="mt-2 flex items-center gap-2 text-sm text-primary/65">
              <AppIcon name="calendar" :size="16" />
              {{ property.lastVisit ? `Last visit ${property.lastVisit}` : "No visits yet" }}
            </p>
          </div>
        </AppCard>

        <AppCard v-for="plan in property.plans" :key="plan.name" data-testid="property-plan">
          <p class="text-xs font-bold tracking-widest text-primary/45 uppercase">Active plan</p>
          <p class="mt-3 text-2xl font-black text-primary">{{ plan.name }}</p>
          <div v-if="plan.frequency" class="mt-5 grid grid-cols-2 gap-3">
            <div class="rounded-2xl bg-primary-soft p-4"><p class="text-xs text-primary/50">Frequency</p><p class="mt-1 font-bold text-primary">{{ plan.frequency }}</p></div>
            <div v-if="plan.pricePerVisit != null" class="rounded-2xl bg-accent-soft p-4"><p class="text-xs text-primary/50">Per visit</p><p class="mt-1 font-bold text-primary">R {{ plan.pricePerVisit.toFixed(2) }}</p></div>
          </div>
        </AppCard>
        <AppCard v-if="!property.plans.length" data-testid="property-plan">
          <p class="text-xs font-bold tracking-widest text-primary/45 uppercase">Plan</p>
          <p class="mt-3 text-lg font-black text-primary">No plan on this property</p>
          <p class="mt-1 text-sm leading-6 text-primary/65">
            Want us to look after this garden? <router-link to="/portal/support" class="font-bold text-primary underline">Contact us</router-link>.
          </p>
        </AppCard>

        <AppCard data-testid="access-notes">
          <p class="text-xs font-bold tracking-widest text-primary/45 uppercase">Access notes</p>
          <p class="mt-3 text-sm leading-6 whitespace-pre-line" :class="property.accessNotes ? 'text-primary' : 'text-primary/50'">
            {{ property.accessNotes ?? "No access notes yet." }}
          </p>
        </AppCard>
      </div>
    </AsyncState>
  </ThumbPage>
</template>
