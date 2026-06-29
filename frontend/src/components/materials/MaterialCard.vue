<script setup lang="ts">
import { ref } from 'vue'
import type { MaterialItem } from '@/types'

defineProps<{ material: MaterialItem }>()
defineEmits<{ click: [] }>()

const hovered = ref(false)
</script>

<template>
  <div
    class="group relative bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden cursor-pointer transition-all hover:border-emerald-500/30 hover:shadow-lg hover:shadow-emerald-500/5"
    @mouseenter="hovered = true"
    @mouseleave="hovered = false"
    @click="$emit('click')"
  >
    <!-- Thumbnail -->
    <div class="aspect-square bg-zinc-950 flex items-center justify-center overflow-hidden">
      <img
        v-if="material.png_path"
        :src="material.png_path"
        :alt="material.name"
        class="w-full h-full object-contain p-4"
        loading="lazy"
      />
      <!-- Hover: play MP4 preview -->
      <video
        v-if="hovered && material.mp4_path"
        :src="material.mp4_path"
        autoplay
        loop
        muted
        playsinline
        class="absolute inset-0 w-full h-full object-contain p-4 bg-zinc-950"
      />
      <div v-if="!material.png_path && !material.mp4_path"
        class="text-zinc-600 text-sm">
        无预览
      </div>
    </div>

    <!-- Info bar -->
    <div class="p-3 border-t border-zinc-800">
      <p class="text-sm text-zinc-300 truncate font-medium">{{ material.name }}</p>
      <p class="text-xs text-zinc-500 mt-0.5">{{ material.type }} / {{ material.category }}</p>
    </div>
  </div>
</template>
