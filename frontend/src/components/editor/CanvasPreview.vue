<script setup lang="ts">
import type { SlotConfig } from '@/types'

defineProps<{
  template: any
  selectedSlotIndex: number
}>()

defineEmits<{
  selectSlot: [index: number]
  updateSlotPosition: [index: number, x: number, y: number]
}>()
</script>

<template>
  <div class="flex-1 bg-zinc-950 border border-zinc-800 rounded-lg overflow-hidden relative min-h-[300px]">
    <div class="absolute inset-0 flex items-center justify-center text-zinc-600 text-sm">
      <div class="text-center">
        <p class="text-lg">📐</p>
        <p class="mt-1">画布预览</p>
        <p class="text-xs mt-0.5">{{ template.canvas.width }}x{{ template.canvas.height }}</p>
        <!-- Region overlay slots -->
        <div class="mt-3 grid grid-cols-2 gap-1.5 text-xs">
          <div
            v-for="(slot, i) in template.slots"
            :key="i"
            @click="$emit('selectSlot', Number(i))"
            :class="[
              'px-2 py-1 rounded cursor-pointer transition-colors',
              i === selectedSlotIndex
                ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                : 'bg-zinc-800 text-zinc-500 hover:text-zinc-300 border border-zinc-700',
            ]"
          >
            {{ slot.name }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
