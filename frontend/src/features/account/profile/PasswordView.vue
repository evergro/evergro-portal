<script setup lang="ts">
import { reactive, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import ToastMessage from "@/components/ToastMessage.vue";
import { useUpdatePassword } from "@/data/useProfile";

type Field = "current" | "password" | "confirm";
type ServerError = { exc_type?: string; messages?: string[] };

const fields: { key: Field; label: string; autocomplete: string }[] = [
  { key: "current", label: "Current password", autocomplete: "current-password" },
  { key: "password", label: "New password", autocomplete: "new-password" },
  { key: "confirm", label: "Confirm new password", autocomplete: "new-password" },
];
// Which field a server refusal belongs under
const errorField: Record<string, Field> = { WrongPassword: "current", TooManyTries: "current", WeakPassword: "password" };

const updatePassword = useUpdatePassword();
const values = reactive<Record<Field, string>>({ current: "", password: "", confirm: "" });
const errors = reactive<Record<Field, string>>({ current: "", password: "", confirm: "" });
const toast = ref("");

function isValid() {
  errors.current = values.current ? "" : "Enter your current password.";
  errors.password = values.password ? "" : "Enter a new password.";
  errors.confirm = values.confirm === values.password ? "" : "The new passwords don’t match.";
  return !errors.current && !errors.password && !errors.confirm;
}

async function save() {
  if (!isValid()) return;
  try {
    await updatePassword.submit({ old_password: values.current, new_password: values.password });
  } catch (error) {
    const { exc_type, messages } = error as ServerError;
    errors[errorField[exc_type ?? ""] ?? "current"] = messages?.[0] ?? "Something went wrong. Please try again.";
    return;
  }
  Object.assign(values, { current: "", password: "", confirm: "" });
  toast.value = "Password changed. Other devices are logged out";
  window.setTimeout(() => (toast.value = ""), 3000);
}
</script>

<template>
  <ThumbPage><form novalidate @submit.prevent="save">
    <AppCard>
      <label v-for="field in fields" :key="field.key" class="mb-5 block last:mb-0">
        <span class="mb-2 block text-sm font-bold text-primary">{{ field.label }}</span>
        <input
          v-model="values[field.key]"
          type="password"
          :autocomplete="field.autocomplete"
          :aria-invalid="!!errors[field.key]"
          :aria-describedby="`${field.key}-error`"
          class="min-h-12 w-full rounded-2xl border bg-stone-50 px-4 outline-none focus:border-primary focus:ring-3 focus:ring-primary/8"
          :class="errors[field.key] ? 'border-red-400' : 'border-primary/12'"
          @input="errors[field.key] = ''"
        />
        <span :id="`${field.key}-error`" class="mt-1.5 block text-xs font-semibold text-red-700" role="alert">{{ errors[field.key] }}</span>
      </label>
    </AppCard>
    <p class="mt-4 px-1 text-xs leading-5 text-stone-500">Changing your password logs you out on every other phone and computer. You stay logged in here.</p>
    <div class="sticky bottom-0 mt-6 bg-[#f7f9f7]/90 py-4 backdrop-blur md:static md:bg-transparent">
      <AppButton type="submit" :disabled="updatePassword.loading">{{ updatePassword.loading ? "Saving…" : "Save password" }}</AppButton>
    </div>
    <ToastMessage :message="toast" />
  </form></ThumbPage>
</template>
