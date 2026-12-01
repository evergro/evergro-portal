<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { useOfferFlow } from "@/data/useOfferFlow";
import GuideShell from "./components/GuideShell.vue";
import { offerStep, usePromoFlow } from "./usePromoFlow";

// The campaign's own questions, one at a time (spec 025). What each answer does is decided on the server.
const router = useRouter();
const { state } = usePromoFlow();
const flow = useOfferFlow(String(useRoute().params.campaign));
const questions = computed(() => flow.data?.questions ?? []);
const index = ref(0);
const question = computed(() => questions.value[index.value]);

function advance() {
  if (index.value < questions.value.length - 1) {
    index.value++;
    window.scrollTo({ top: 0 });
  } else router.push(offerStep("measure"));
}

function choose(key: string) {
  state.answers[question.value.key] = key;
  window.setTimeout(advance, 220);
}

function back() {
  if (index.value > 0) index.value--;
  else router.push(offerStep("address"));
}
</script>

<template>
  <GuideShell :step="2" :steps="5">
    <template #back>
      <button type="button" class="grid size-11 shrink-0 place-items-center rounded-full bg-white/10 hover:bg-white/15" aria-label="Back" @click="back"><AppIcon name="back" :size="20" /></button>
    </template>
    <div v-if="flow.data && !flow.data.offer.isActive" class="pt-8" data-testid="offer-ended"><h1 class="text-3xl font-black uppercase">This offer has ended</h1></div>
    <div v-else-if="!questions.length && flow.data" class="flex flex-1 flex-col pt-6">
      <p class="text-white/70">Tell us about your lawn on the next screen.</p>
      <button type="button" class="mt-auto min-h-14 rounded-2xl bg-accent font-extrabold text-primary" @click="router.push(offerStep('measure'))">Continue</button>
    </div>
    <div v-else-if="question" :key="question.key" class="flex flex-1 flex-col pt-4">
      <p class="text-xs font-extrabold tracking-[0.16em] text-accent uppercase">Question {{ index + 1 }} of {{ questions.length }}</p>
      <h1 class="mt-2 text-3xl leading-[1.05] font-black tracking-tight uppercase" data-testid="offer-question">{{ question.title }}</h1>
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
            <span class="block font-extrabold">{{ answer.label }}</span>
            <span v-if="answer.hint" class="block text-sm" :class="state.answers[question.key] === answer.key ? 'text-primary/70' : 'text-white/55'">{{ answer.hint }}</span>
          </span>
        </button>
      </div>
      <section v-if="question.why" class="mt-6 rounded-2xl border border-white/12 bg-white/6 p-4">
        <p class="flex items-center gap-2 text-xs font-extrabold tracking-[0.14em] text-accent uppercase"><AppIcon name="spark" :size="14" />Why we ask</p>
        <p class="mt-2 text-sm leading-6 text-white/80">{{ question.why }}</p>
      </section>
    </div>
  </GuideShell>
</template>
