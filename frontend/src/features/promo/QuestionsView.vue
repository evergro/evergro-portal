<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { useOfferFlow } from "@/data/useOfferFlow";
import GuideShell from "./components/GuideShell.vue";
import { offerStep, usePromoFlow } from "./usePromoFlow";

// The campaign's own questions, one at a time, like a chat (spec 025). What each answer does is decided on the server.
const router = useRouter();
const { state } = usePromoFlow();
const campaign = String(useRoute().params.campaign);
const flow = useOfferFlow(campaign);
const questions = computed(() => flow.data?.questions ?? []);
const index = ref(0);
const question = computed(() => questions.value[index.value]);
const picked = computed(() => question.value?.answers.find((answer) => answer.key === state.answers[question.value.key]));
const progress = computed(() => (questions.value.length ? (index.value + (picked.value ? 1 : 0)) / questions.value.length : 0));
// The picture beside the question on a desktop: the question's own, else the campaign's hero image
const image = computed(() => question.value?.image || flow.data?.offer.heroImage || null);
const proof = ["Photos after every visit", "Insured crew, same crew every week", "No contract, cancel any time"];
let timer = 0;

// An offer that is not running goes to the standard page, like the offer page does
if (campaign !== "standard") {
  const stop = setInterval(() => {
    if (!flow.data) return;
    clearInterval(stop);
    if (!flow.data.offer.isActive) router.replace("/offer/standard/address");
  }, 100);
  onBeforeUnmount(() => clearInterval(stop));
}

function advance() {
  window.clearTimeout(timer);
  if (index.value < questions.value.length - 1) index.value++;
  else router.push(offerStep("measure"));
}

function choose(key: string) {
  window.clearTimeout(timer);
  state.answers[question.value.key] = key;
  // A friendly reply stays on screen long enough to read, then the next question comes
  timer = window.setTimeout(advance, picked.value?.reply ? 1300 : 250);
}

function back() {
  window.clearTimeout(timer);
  if (index.value > 0) index.value--;
  else router.push(offerStep("address"));
}
onBeforeUnmount(() => window.clearTimeout(timer));
</script>

<template>
  <GuideShell wide :step="2" :steps="5">
    <template #back>
      <button type="button" class="grid size-11 shrink-0 place-items-center rounded-full bg-white/10 hover:bg-white/15" aria-label="Back" @click="back"><AppIcon name="back" :size="20" /></button>
    </template>

    <div v-if="flow.data && !questions.length" class="flex flex-1 flex-col pt-6">
      <p class="text-white/70">Tell us about your lawn on the next screen.</p>
      <button type="button" class="mt-8 min-h-14 rounded-2xl bg-accent font-extrabold text-primary md:w-64" @click="router.push(offerStep('measure'))">Continue</button>
    </div>

    <div v-else-if="question" :key="question.key" class="grid flex-1 gap-8 pt-4 md:grid-cols-2 md:items-center md:gap-14 md:pt-0" data-testid="offer-questions">
      <div class="mx-auto w-full max-w-md md:mx-0">
        <div class="h-1 w-full overflow-hidden rounded-full bg-white/15" aria-hidden="true">
          <span class="block h-full rounded-full bg-accent transition-all duration-700" :style="{ width: `${Math.max(progress, 0.04) * 100}%` }" />
        </div>
        <p v-if="question.leadIn" class="mt-6 text-lg text-white/70" data-testid="offer-lead-in">{{ question.leadIn }}</p>
        <h1 class="mt-2 text-3xl leading-[1.1] font-black tracking-tight md:text-4xl" data-testid="offer-question">{{ question.title }}</h1>
        <div class="mt-6 space-y-3" role="radiogroup" :aria-label="question.title">
          <button
            v-for="answer in question.answers"
            :key="answer.key"
            type="button"
            role="radio"
            :aria-checked="state.answers[question.key] === answer.key"
            :data-testid="`offer-answer-${question.key}-${answer.key}`"
            class="flex min-h-16 w-full items-center gap-4 rounded-2xl border px-4 py-3 text-left transition active:scale-[0.99]"
            :class="state.answers[question.key] === answer.key ? 'border-accent bg-accent text-primary' : 'border-white/15 bg-white/7 hover:bg-white/12'"
            @click="choose(answer.key)"
          >
            <span class="min-w-0 flex-1">
              <span class="block text-lg font-extrabold">{{ answer.label }}</span>
              <span v-if="answer.hint" class="block text-sm" :class="state.answers[question.key] === answer.key ? 'text-primary/70' : 'text-white/55'">{{ answer.hint }}</span>
            </span>
          </button>
        </div>
        <p class="mt-4 min-h-6 font-bold text-accent" aria-live="polite" data-testid="offer-reply">{{ picked?.reply }}</p>
        <p v-if="question.why" class="mt-4 flex items-start gap-2 text-sm leading-6 text-white/65"><AppIcon name="spark" :size="14" class="mt-1.5 shrink-0 text-accent" /><span><span class="font-bold text-white/80">Why we ask. </span>{{ question.why }}</span></p>
      </div>

      <!-- Desktop only: a picture that backs the question up, or the promises that make an answer safe to give -->
      <aside class="hidden md:block" data-testid="offer-question-aside">
        <img v-if="image" :src="image" alt="" class="max-h-[60dvh] w-full rounded-[2rem] object-cover" />
        <ul v-else class="space-y-4 rounded-[2rem] border border-white/12 bg-white/6 p-8">
          <li v-for="line in proof" :key="line" class="flex items-center gap-4 text-xl font-black"><span class="grid size-10 shrink-0 place-items-center rounded-full bg-accent text-primary"><AppIcon name="check" :size="18" /></span>{{ line }}</li>
        </ul>
      </aside>
    </div>
  </GuideShell>
</template>
