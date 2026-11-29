<script setup lang="ts">
import { FileUploader } from "frappe-ui";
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
      <div class="flex items-center gap-4">
        <UserAvatar :avatar="profile.data.avatar" :image="profile.data.image" class="size-16 shrink-0 [&>div]:!text-xl" />
        <div class="min-w-0">
          <button
            type="button"
            class="rounded-full border border-primary/15 bg-white px-4 py-2 text-sm font-bold text-primary transition hover:bg-primary-soft disabled:opacity-50"
            :disabled="uploading"
            @click="openFileSelector"
          >
            {{ uploading ? `Uploading ${progress}%` : profile.data.image ? "Change photo" : "Add a photo" }}
          </button>
          <p id="picture-error" class="mt-1.5 text-xs font-semibold text-red-700" role="alert">{{ error }}</p>
        </div>
      </div>
    </template>
  </FileUploader>
</template>
