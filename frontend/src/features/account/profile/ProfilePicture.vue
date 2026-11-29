<script setup lang="ts">
import { FileUploader } from "frappe-ui";
import AppIcon from "@/components/AppIcon.vue";
import UserAvatar from "@/components/UserAvatar.vue";
import { config } from "@/config/env";
import { useProfile } from "@/data/useProfile";

defineEmits<{ saved: [] }>();

const profile = useProfile();
// The server checks the real content; this only stops an obvious wrong pick sooner
const fileTypes = ["image/jpeg", "image/png", "image/webp"];

function checkType(file: File) {
  return fileTypes.includes(file.type) ? undefined : "Choose a JPEG, PNG or WebP picture.";
}
</script>

<template>
  <FileUploader
    v-if="profile.data"
    :file-types="fileTypes"
    :upload-endpoint="`/api/method/${config.apiPath}.upload_profile_picture`"
    :validate-file="checkType"
    @success="profile.reload().then(() => $emit('saved'))"
  >
    <template #default="{ openFileSelector, uploading, progress, error }">
      <div class="flex flex-col items-center">
        <div class="relative">
          <UserAvatar
            :avatar="profile.data.avatar"
            :image="profile.data.image"
            class="size-24 shadow-lg shadow-primary/15 [&>div]:!text-3xl"
            :class="{ 'opacity-60': uploading }"
          />
          <button
            type="button"
            class="absolute -right-0.5 -bottom-0.5 grid size-9 place-items-center rounded-full bg-primary text-white ring-4 ring-white transition hover:bg-primary/90 active:scale-95 disabled:opacity-50"
            :aria-label="profile.data.image ? 'Change photo' : 'Add a photo'"
            :title="profile.data.image ? 'Change photo' : 'Add a photo'"
            :disabled="uploading"
            @click="openFileSelector"
          >
            <AppIcon name="edit" :size="16" />
          </button>
        </div>
        <p v-if="uploading" class="mt-2 text-xs font-semibold text-stone-500" role="status">Uploading {{ progress }}%</p>
        <p id="picture-error" class="mt-2 text-center text-xs font-semibold text-red-700" role="alert">{{ error }}</p>
      </div>
    </template>
  </FileUploader>
</template>
