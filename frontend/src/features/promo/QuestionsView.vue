<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { useOfferFlow } from "@/data/useOfferFlow";
import StepAside from "./components/StepAside.vue";
import StepShell from "./components/StepShell.vue";
import { ACKNOWLEDGE_MS, REPLY_MS } from "./feedback";
import { getJourneyProgress, offerStep, usePromoFlow } from "./usePromoFlow";
import { useQuestionCount } from "./useQuestionCount";

// The campaign's own questions, one at a time, like a chat (spec 025). What each answer does is decided on the server.
const router = useRouter();
const { state } = usePromoFlow();
const campaign = String(useRoute().params.campaign);
const flow = useOfferFlow(campaign);
useQuestionCount(flow);
const questions = computed(() => flow.data?.questions ?? []);
const index = ref(0);
const question = computed(() => questions.value[index.value]);
const picked = computed(() => question.value?.answers.find((answer) => answer.key === state.answers[question.value.key]));
// An answer counts as a step of the journey the moment it is given, so the one bar moves with every tap
const progress = computed(() => getJourneyProgress("questions", state.questionCount, index.value + (picked.value ? 1 : 0)));
// The picture beside the question on a desktop, and full-bleed behind it on a phone (spec 049 Decision 16): the
// question's own or its default by key, from the server; else the promises. Never the hero (spec 048 Decision 10)
const image = computed(() => question.value?.image ?? null);
let timer = 0;

// An offer that is not running goes to the standard page, like the offer page does
watch(
  () => flow.data,
  (data) => {
    if (data && !data.offer.isActive && campaign !== "standard") router.replace("/offer/standard/address");
  },
);

function advance() {
  window.clearTimeout(timer);
  if (index.value < questions.value.length - 1) index.value++;
  else router.push(offerStep("measure"));
}

function choose(key: string) {
  window.clearTimeout(timer);
  state.answers[question.value.key] = key;
  // A new answer may change how often we come, so the plan's own choice starts again
  state.frequency = "";
  // The friendly reply, or "Got it", stays long enough to read before the next question comes
  timer = window.setTimeout(advance, picked.value?.reply ? REPLY_MS : ACKNOWLEDGE_MS);
}

function back() {
  window.clearTimeout(timer);
  if (index.value > 0) index.value--;
  else router.push(offerStep("address"));
}
onBeforeUnmount(() => window.clearTimeout(timer));
</script>

<template>
  <StepShell :progress="progress" is-story :story-image="image">
    <template #back>
      <button type="button" class="grid size-11 shrink-0 place-items-center rounded-full bg-white/10 hover:bg-white/15" aria-label="Back" @click="back"><AppIcon name="back" :size="20" /></button>
    </template>

    <div v-if="flow.data && !questions.length" class="flex flex-col">
      <p class="text-white/70">Tell us about your lawn on the next screen.</p>
      <button type="button" class="mt-8 h-12 rounded-xl bg-accent font-bold text-primary" @click="router.push(offerStep('measure'))">Continue</button>
    </div>

    <div v-else-if="question" :key="question.key" data-testid="offer-questions">
      <p v-if="question.leadIn" class="text-[clamp(0.95rem,2.3dvh,1.125rem)] text-white/70" data-testid="offer-lead-in">{{ question.leadIn }}</p>
      <h1 class="mt-1 text-[clamp(1.5rem,4.2dvh,2.25rem)] leading-[1.1] font-black tracking-tight" data-testid="offer-question">{{ question.title }}</h1>
      <div class="mt-[clamp(0.75rem,2.4dvh,1.5rem)] space-y-[clamp(0.375rem,1.2dvh,0.75rem)]" role="radiogroup" :aria-label="question.title">
        <button
          v-for="answer in question.answers"
          :key="answer.key"
          type="button"
          role="radio"
          :aria-checked="state.answers[question.key] === answer.key"
          :data-testid="`offer-answer-${question.key}-${answer.key}`"
          class="flex min-h-[clamp(2.75rem,7dvh,4rem)] w-full items-center gap-4 rounded-2xl border px-4 py-1.5 text-left transition active:scale-[0.99] motion-reduce:transition-none motion-reduce:active:scale-100"
          :class="state.answers[question.key] === answer.key ? 'border-accent bg-accent text-primary' : 'border-white/15 bg-white/7 hover:bg-white/12'"
          @click="choose(answer.key)"
        >
          <span class="min-w-0 flex-1 text-base font-extrabold">{{ answer.label }}</span>
        </button>
      </div>
      <p class="mt-3 flex min-h-6 items-center gap-2 font-bold text-accent" aria-live="polite" data-testid="offer-reply"><template v-if="picked"><AppIcon name="check" :size="16" />{{ picked.reply || "Got it" }}</template></p>
      <p v-if="question.why" class="mt-2 flex items-start gap-2 text-sm leading-5 text-white/65"><AppIcon name="spark" :size="14" class="mt-1 shrink-0 text-accent" /><span><span class="font-bold text-white/80">Why we ask. </span>{{ question.why }}</span></p>
    </div>
    <template #aside><StepAside :image="image" /></template>
  </StepShell>
</template>
