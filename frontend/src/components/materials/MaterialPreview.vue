<script setup lang="ts">
import { PhX, PhTrash } from '@phosphor-icons/vue'
import type { MaterialItem } from '@/types'

defineProps<{ material: MaterialItem | null }>()
defineEmits<{ close: []; delete: [] }>()
</script>

<template>
  <Teleport to="body">
    <div
      v-if="material"
      class="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center"
      @click.self="$emit('close')"
    >
      <div class="relative bg-zinc-900 border border-zinc-700 rounded-lg max-w-3xl w-full mx-4 overflow-hidden">
        <!-- Header -->
        <div class="flex items-center justify-between px-5 py-3 border-b border-zinc-800">
          <div>
            <h3 class="text-lg font-medium text-zinc-100">{{ material.name }}</h3>
            <p class="text-sm text-zinc-500">{{ material.type }} / {{ material.category }}</p>
          </div>
          <div class="flex items-center gap-2">
            <button
              @click="$emit('delete')"
              class="p-2 text-zinc-500 hover:text-rose-400 transition-colors rounded-lg hover:bg-zinc-800"
              title="删除"
            >
              <PhTrash :size="18" />
            </button>
            <button
              @click="$emit('close')"
              class="p-2 text-zinc-400 hover:text-zinc-200 transition-colors rounded-lg hover:bg-zinc-800"
            >
              <PhX :size="18" />
            </button>
          </div>
        </div>

        <!-- Content -->
        <div class="p-5">
          <video
            v-if="material.mp4_path"
            :src="material.mp4_path"
            autoplay
            loop
            controls
            class="w-full max-h-[60vh] rounded-lg bg-black"
          />
          <img
            v-else-if="material.png_path"
            :src="material.png_path"
            :alt="material.name"
            class="w-full max-h-[60vh] object-contain rounded-lg bg-black"
          />
          <div v-else class="text-zinc-500 text-center py-16">无预览资源</div>
        </div>

        <!-- Info -->
        <div class="px-5 pb-4 grid grid-cols-2 gap-3 text-sm">
          <div>
            <span class="text-zinc-500">PNG: </span>
            <code class="text-zinc-400 text-xs break-all">{{ material.png_path || '无' }}</code>
          </div>
          <div>
            <span class="text-zinc-500">MP4: </span>
            <code class="text-zinc-400 text-xs break-all">{{ material.mp4_path || '无' }}</code>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>
