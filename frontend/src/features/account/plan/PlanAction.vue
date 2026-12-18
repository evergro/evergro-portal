<script setup lang="ts">
import { computed, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import AsyncState from "@/components/AsyncState.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import { useProperty } from "@/data/useProperties";
import CancelView from "./CancelView.vue";
import ChangeView from "./ChangeView.vue";
import PauseView from "./PauseView.vue";

// Pause, change and cancel of the property's plan: the subscription comes from the property, so a link never asks for one
const props = defineProps<{ action: "pause" | "change" | "cancel" }>();
const route = useRoute();
const router = useRouter();
const propertyId = computed(() => String(route.params.id));
const resource = useProperty(() => propertyId.value);
const subscriptions = computed(() => [...new Set((resource.data?.plans ?? []).map((plan) => plan.subscription))]);
const wanted = computed(() => (typeof route.query.plan === "string" ? route.query.plan : ""));
const subscription = computed(() => (subscriptions.value.includes(wanted.value) ? wanted.value : (subscriptions.value[0] ?? "")));
const views = { pause: PauseView, change: ChangeView, cancel: CancelView };

// A property with no plan has nothing to pause, change or cancel: back to the property
watch(
  () => resource.data,
  (property) => {
    if (property && !subscriptions.value.length) router.replace(`/portal/account/properties/${encodeURIComponent(propertyId.value)}`);
  },
  { immediate: true },
);
</script>

<template>
  <ThumbPage v-if="!subscription" max-width="max-w-3xl"><AsyncState :resource="resource" empty-text="We couldn’t find that property."><span /></AsyncState></ThumbPage>
  <component :is="views[props.action]" v-else :plan="subscription" :property-id="propertyId" />
</template>
