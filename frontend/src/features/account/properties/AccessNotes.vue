<script setup lang="ts">
import { ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import { useUpdateAccessNotes } from "@/data/useProperties";
import type { Property } from "@/types";

// Gate codes, dogs and parking for the crew. The customer edits them here, staff and crew read them on the Address.
const props = defineProps<{ property: Property }>();
const emit = defineEmits<{ saved: [property: Property] }>();
const update = useUpdateAccessNotes();
const isEditing = ref(false);
const draft = ref("");
const error = ref("");

function startEditing() {
  draft.value = props.property.accessNotes ?? "";
  error.value = "";
  isEditing.value = true;
}

async function save() {
  try {
    const saved = await update.submit({ property_id: props.property.id, notes: draft.value });
    isEditing.value = false;
    // The server answers with the whole property. Nothing to show when the answer is empty
    if (saved) emit("saved", saved);
  } catch (failure) {
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "Something went wrong. Please try again.";
  }
}
</script>

<template>
  <AppCard data-testid="access-notes">
    <div class="flex items-center justify-between gap-3">
      <p class="text-xs font-bold tracking-widest text-primary/45 uppercase">Access notes</p>
      <button
        v-if="!isEditing"
        type="button"
        class="flex min-h-11 items-center gap-1.5 rounded-xl px-3 text-sm font-bold text-primary hover:bg-primary-soft"
        @click="startEditing"
      >
        <AppIcon name="edit" :size="16" />Edit
      </button>
    </div>
    <p v-if="!isEditing" class="mt-3 text-sm leading-6 whitespace-pre-line" :class="property.accessNotes ? 'text-primary' : 'text-primary/50'">
      {{ property.accessNotes ?? "No access notes yet. Tell the crew about gate codes, pets or where to park." }}
    </p>
    <form v-else class="mt-3" novalidate @submit.prevent="save">
      <label for="access-notes" class="sr-only">Access notes</label>
      <textarea
        id="access-notes"
        v-model="draft"
        rows="4"
        placeholder="Gate code, pets, where to park"
        :aria-invalid="!!error"
        aria-describedby="access-notes-error"
        class="w-full rounded-2xl border bg-stone-50 px-4 py-3 text-sm leading-6 outline-none focus:border-primary focus:ring-3 focus:ring-primary/8"
        :class="error ? 'border-red-400' : 'border-primary/12'"
        @input="error = ''"
      />
      <span id="access-notes-error" class="mt-1.5 block text-xs font-semibold text-red-700" role="alert">{{ error }}</span>
      <p class="mt-1 text-xs text-primary/55">The crew sees these notes before every visit.</p>
      <div class="mt-4 grid grid-cols-2 gap-3">
        <AppButton variant="secondary" :disabled="update.loading" @click="isEditing = false">Cancel</AppButton>
        <AppButton type="submit" :disabled="update.loading">{{ update.loading ? "Saving…" : "Save notes" }}</AppButton>
      </div>
    </form>
  </AppCard>
</template>
