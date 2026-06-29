<script setup lang="ts">
import { PhEmpty } from '@phosphor-icons/vue'

defineProps<{
  title?: string
  description?: string
  action?: string
}>()

defineEmits<{ actionClick: [] }>()
</script>

<template>
  <div class="flex flex-col items-center justify-center py-16 text-center">
    <PhEmpty :size="48" class="text-zinc-600 mb-4" />
    <h3 class="text-lg font-medium text-zinc-400">{{ title || '暂无数据' }}</h3>
    <p class="text-zinc-500 text-sm mt-1 max-w-sm">
      {{ description || '这里还没有任何内容。' }}
    </p>
    <button
      v-if="action"
      @click="$emit('actionClick')"
      class="mt-4 px-4 py-2 bg-emerald-500/15 text-emerald-400 rounded-lg text-sm hover:bg-emerald-500/25 transition-colors active:scale-[0.98]"
    >
      {{ action }}
    </button>
  </div>
</template>
