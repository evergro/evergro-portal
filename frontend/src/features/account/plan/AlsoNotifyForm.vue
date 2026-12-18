<script setup lang="ts">
import { computed, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import { useSaveAlsoNotify } from "@/data/usePlan";
import type { AlsoNotify } from "@/types";

// One extra person who also hears about visits by WhatsApp (spec 061 Decision 20). Visit messages only, never marketing.
const props = defineProps<{ subscription: string; current: AlsoNotify | null }>();
const emit = defineEmits<{ saved: [message: string] }>();

const save = useSaveAlsoNotify();
const isOpen = ref(false);
const name = ref(props.current?.name ?? "");
const phone = ref(props.current?.phone ?? "");
const isAgreed = ref(props.current?.isAgreed ?? false);
const error = computed(() => (save.error as { messages?: string[] } | null)?.messages?.[0] ?? (save.error ? "We could not save this. Please try again." : ""));
const inputClass = "min-h-12 w-full rounded-2xl border border-primary/12 bg-stone-50 px-4 text-sm outline-none focus:border-primary focus:ring-3 focus:ring-primary/8";

async function submit(remove = false) {
  await save.submit({ subscription: props.subscription, name: remove ? "" : name.value, phone: remove ? "" : phone.value, is_agreed: remove ? 0 : Number(isAgreed.value) });
  if (remove) [name.value, phone.value, isAgreed.value] = ["", "", false];
  isOpen.value = false;
  emit("saved", remove ? "We will stop telling them." : "Saved. They will get visit messages too.");
}
</script>

<template>
  <div class="mt-4 border-t border-primary/8 pt-4" data-testid="also-notify">
    <p v-if="current && !isOpen" class="text-sm text-stone-700">
      Visit messages also go to <strong class="text-primary">{{ current.name }}</strong>.
    </p>
    <AppButton v-if="!isOpen" variant="secondary" class="mt-2" data-testid="also-notify-open" @click="isOpen = true">
      {{ current ? "Change who we also tell" : "Also tell someone about visits" }}
    </AppButton>
    <form v-else class="space-y-3" novalidate @submit.prevent="submit()">
      <p class="text-sm text-stone-600">They get the visit messages on WhatsApp, such as the day before and when we are done. Nothing else.</p>
      <label class="block">
        <span class="mb-1 block text-sm font-bold text-primary">Their name</span>
        <input v-model.trim="name" type="text" autocomplete="off" :class="inputClass" data-testid="also-notify-name" />
      </label>
      <label class="block">
        <span class="mb-1 block text-sm font-bold text-primary">Their mobile number</span>
        <input v-model.trim="phone" type="tel" autocomplete="off" :class="inputClass" data-testid="also-notify-phone" />
      </label>
      <label class="flex min-h-11 items-start gap-3 text-sm text-stone-700">
        <input v-model="isAgreed" type="checkbox" class="mt-0.5 size-5" data-testid="also-notify-agreed" />
        They know about this and are happy to get these messages.
      </label>
      <p v-if="error" role="alert" class="text-sm font-semibold text-red-700">{{ error }}</p>
      <AppButton type="submit" :disabled="save.loading" data-testid="also-notify-save">Save</AppButton>
      <AppButton v-if="current" variant="secondary" :disabled="save.loading" data-testid="also-notify-remove" @click="submit(true)">Stop telling them</AppButton>
      <AppButton variant="secondary" @click="isOpen = false">Close</AppButton>
    </form>
  </div>
</template>
