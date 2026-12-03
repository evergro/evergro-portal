<script setup lang="ts">
// The spot Add point uses (owner, 2026-12-03): a solid dot on the exact point, with four arms that stop short of it so
// nothing covers the corner being placed. White under the green keeps it clear on grass, paving and roofs alike.
// It never takes a tap; the map pans under it.
</script>

<template>
  <svg class="pointer-events-none absolute top-1/2 left-1/2 z-[1] size-12 -translate-x-1/2 -translate-y-1/2 text-primary" viewBox="0 0 48 48" aria-hidden="true">
    <g stroke-linecap="round">
      <path d="M24 3v12M24 33v12M3 24h12M33 24h12" stroke="white" stroke-width="6" />
      <path d="M24 3v12M24 33v12M3 24h12M33 24h12" stroke="currentColor" stroke-width="2.5" />
    </g>
    <circle cx="24" cy="24" r="7" fill="white" />
    <circle cx="24" cy="24" r="4.5" fill="currentColor" />
  </svg>
</template>
