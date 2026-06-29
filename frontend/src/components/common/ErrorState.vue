<script setup lang="ts">
import { PhWarning } from '@phosphor-icons/vue'

defineProps<{ message?: string }>()
defineEmits<{ retry: [] }>()
</script>

<template>
  <div class="flex flex-col items-center justify-center py-16 text-center">
    <PhWarning :size="48" class="text-rose-500 mb-4" />
    <h3 class="text-lg font-medium text-zinc-300">加载失败</h3>
    <p class="text-zinc-500 text-sm mt-1 max-w-sm">
      {{ message || '发生了未知错误，请稍后重试。' }}
    </p>
    <button
      @click="$emit('retry')"
      class="mt-4 px-4 py-2 bg-zinc-800 text-zinc-300 rounded-lg text-sm hover:bg-zinc-700 transition-colors active:scale-[0.98]"
    >
      重试
    </button>
  </div>
</template>
