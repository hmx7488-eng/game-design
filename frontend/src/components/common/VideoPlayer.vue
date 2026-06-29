<script setup lang="ts">
defineProps<{
  src: string
  poster?: string
}>()
</script>

<template>
  <div class="relative bg-black rounded-lg overflow-hidden">
    <video
      :src="src"
      :poster="poster"
      controls
      class="w-full h-auto max-h-[70vh]"
      preload="metadata"
    >
      您的浏览器不支持视频播放。
    </video>
  </div>
</template>
