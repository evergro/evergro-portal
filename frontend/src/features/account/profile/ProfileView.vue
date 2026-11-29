<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import { RouterLink, onBeforeRouteLeave } from "vue-router";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import ConfirmDialog from "@/components/ConfirmDialog.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import ToastMessage from "@/components/ToastMessage.vue";
import { useProfile, useUpdateProfile } from "@/data/useProfile";
import { isSouthAfricanMobile } from "./phone";
import ProfilePicture from "./ProfilePicture.vue";

type ServerError = { exc_type?: string; messages?: string[] };

const profile = useProfile();
const updateProfile = useUpdateProfile();
const phone = ref("");
const birthday = ref("");
const errors = reactive({ phone: "", birthday: "" });
const toast = ref("");
const leaveOpen = ref(false);
let resolveLeave: (leave: boolean) => void = () => {};

const inputClass =
  "min-h-12 w-full rounded-2xl border bg-stone-50 px-4 text-sm outline-none focus:border-primary focus:ring-3 focus:ring-primary/8";

// The last day a birthday may be: yesterday, in the customer's own time zone
const latestBirthday = (() => {
  const date = new Date();
  date.setDate(date.getDate() - 1);
  return [date.getFullYear(), date.getMonth() + 1, date.getDate()].map((part) => String(part).padStart(2, "0")).join("-");
})();

// A reload (after a photo upload, say) must not wipe what the customer is still typing,
// so a field follows the server only while it holds the last saved value
watch(
  () => profile.data,
  (data, previous) => {
    if (!data) return;
    if (!previous || phone.value === previous.phone) phone.value = data.phone;
    if (!previous || birthday.value === previous.birthday) birthday.value = data.birthday;
  },
  { immediate: true },
);

const isDirty = computed(
  () => !!profile.data && (phone.value !== profile.data.phone || birthday.value !== profile.data.birthday),
);

function isValid() {
  errors.phone = isSouthAfricanMobile(phone.value) ? "" : "Enter a South African mobile number, like 082 123 4567.";
  errors.birthday = birthday.value > latestBirthday ? "Your birthday must be in the past." : "";
  return !errors.phone && !errors.birthday;
}

function showServerError(error: ServerError) {
  const message = error.messages?.[0] ?? "Something went wrong. Please try again.";
  if (error.exc_type === "InvalidBirthday") errors.birthday = message;
  else errors.phone = message;
}

async function save() {
  if (!isValid()) return;
  try {
    await updateProfile.submit({ phone: phone.value, birthday: birthday.value });
  } catch (error) {
    showServerError(error as ServerError);
    return;
  }
  await profile.reload();
  // The server keeps one form of the number, so show what it saved
  phone.value = profile.data?.phone ?? phone.value;
  birthday.value = profile.data?.birthday ?? birthday.value;
  showToast("Profile saved");
}

function showToast(message: string) {
  toast.value = message;
  window.setTimeout(() => (toast.value = ""), 2000);
}

onBeforeRouteLeave(() => {
  if (!isDirty.value) return true;
  leaveOpen.value = true;
  return new Promise<boolean>((resolve) => (resolveLeave = resolve));
});

function answerLeave(leave: boolean) {
  leaveOpen.value = false;
  resolveLeave(leave);
}

// A refresh or a closed tab cannot use our dialog, so the browser asks
function warnBeforeUnload(event: BeforeUnloadEvent) {
  if (isDirty.value) event.preventDefault();
}
onMounted(() => window.addEventListener("beforeunload", warnBeforeUnload));
onBeforeUnmount(() => window.removeEventListener("beforeunload", warnBeforeUnload));
</script>

<template>
  <ThumbPage>
    <AsyncState :resource="profile">
      <form v-if="profile.data" novalidate @submit.prevent="save">
        <AppCard>
          <div class="space-y-5">
            <ProfilePicture @saved="showToast('Photo saved')" />
            <label class="block">
              <span class="mb-2 block text-sm font-bold text-primary">Full name</span>
              <input :value="profile.data.name" readonly :class="inputClass" class="border-primary/12 text-stone-500" />
            </label>
            <label class="block">
              <span class="mb-2 block text-sm font-bold text-primary">Email</span>
              <input :value="profile.data.email" type="email" readonly :class="inputClass" class="border-primary/12 text-stone-500" />
            </label>
            <p class="text-xs text-stone-500">
              To change your name or email, <RouterLink to="/portal/support" class="font-bold text-primary underline">contact us</RouterLink>.
            </p>
            <label class="block">
              <span class="mb-2 block text-sm font-bold text-primary">Phone</span>
              <input
                v-model.trim="phone"
                type="tel"
                autocomplete="tel"
                :aria-invalid="!!errors.phone"
                aria-describedby="phone-error"
                :class="[inputClass, errors.phone ? 'border-red-400' : 'border-primary/12']"
                @input="errors.phone = ''"
              />
              <span id="phone-error" class="mt-1.5 block text-xs font-semibold text-red-700" role="alert">{{ errors.phone }}</span>
            </label>
            <label class="block">
              <span class="mb-2 block text-sm font-bold text-primary">Birthday</span>
              <input
                v-model="birthday"
                type="date"
                :max="latestBirthday"
                :aria-invalid="!!errors.birthday"
                aria-describedby="birthday-error"
                :class="[inputClass, errors.birthday ? 'border-red-400' : 'border-primary/12']"
                @input="errors.birthday = ''"
              />
              <span id="birthday-error" class="mt-1.5 block text-xs font-semibold text-red-700" role="alert">{{ errors.birthday }}</span>
            </label>
          </div>
        </AppCard>
        <div class="sticky bottom-0 mt-6 bg-[#f7f9f7]/90 py-4 backdrop-blur md:static md:bg-transparent">
          <AppButton type="submit" :disabled="updateProfile.loading || !isDirty">
            {{ updateProfile.loading ? "Saving…" : "Save changes" }}
          </AppButton>
        </div>
      </form>
    </AsyncState>
    <ConfirmDialog
      :open="leaveOpen"
      title="Leave without saving?"
      message="Your changes to your profile will be lost."
      confirm-label="Leave"
      cancel-label="Keep editing"
      @close="answerLeave(false)"
      @confirm="answerLeave(true)"
    />
    <ToastMessage :message="toast" />
  </ThumbPage>
</template>
