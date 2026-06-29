<script setup lang="ts">
defineProps<{ lines?: number }>()
</script>

<template>
  <div class="space-y-3 animate-pulse">
    <div
      v-for="i in (lines || 6)"
      :key="i"
      class="bg-zinc-800 rounded-lg h-24"
    />
  </div>
</template>
