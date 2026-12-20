<script setup lang="ts">
import { watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import AsyncState from "@/components/AsyncState.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import { usePlans } from "@/data/usePlan";

// The old /portal/account/plan addresses (an email link, a bookmark) now open the plan on its property
const props = defineProps<{ action?: "pause" | "change" | "cancel" }>();
const route = useRoute();
const router = useRouter();
const plans = usePlans();

watch(
  () => plans.data,
  (cards) => {
    if (!cards) return;
    const wanted = typeof route.query.plan === "string" ? route.query.plan : "";
    const card = cards.find((item) => item.id === wanted) ?? cards[0];
    if (!card) return router.replace("/portal/account/properties");
    const base = `/portal/account/properties/${encodeURIComponent(card.propertyId)}`;
    router.replace(props.action ? { path: `${base}/${props.action}`, query: { plan: card.id } } : base);
  },
);
</script>

<template>
  <ThumbPage max-width="max-w-3xl"><AsyncState :resource="plans" empty-text="You have no plan yet."><span /></AsyncState></ThumbPage>
</template>
