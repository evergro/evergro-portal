<script setup lang="ts">
import { RouterLink } from "vue-router";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import { useProfile } from "@/data/useProfile";

const profile = useProfile();
const inputClass =
  "min-h-12 w-full rounded-2xl border border-primary/12 bg-stone-50 px-4 text-sm outline-none focus:border-primary focus:ring-3 focus:ring-primary/8";
</script>

<template>
  <ThumbPage>
    <AsyncState :resource="profile">
      <AppCard v-if="profile.data">
        <div class="space-y-5">
          <label class="block">
            <span class="mb-2 block text-sm font-bold text-primary">Full name</span>
            <input :value="profile.data.name" readonly :class="inputClass" class="text-stone-500" />
          </label>
          <label class="block">
            <span class="mb-2 block text-sm font-bold text-primary">Email</span>
            <input :value="profile.data.email" type="email" readonly :class="inputClass" class="text-stone-500" />
          </label>
          <p class="text-xs text-stone-500">
            To change your name or email, <RouterLink to="/portal/support" class="font-bold text-primary underline">contact us</RouterLink>.
          </p>
          <label class="block">
            <span class="mb-2 block text-sm font-bold text-primary">Phone</span>
            <input :value="profile.data.phone" type="tel" readonly :class="inputClass" />
          </label>
          <label class="block">
            <span class="mb-2 block text-sm font-bold text-primary">Birthday</span>
            <input :value="profile.data.birthday" type="date" readonly :class="inputClass" />
          </label>
        </div>
      </AppCard>
    </AsyncState>
  </ThumbPage>
</template>
