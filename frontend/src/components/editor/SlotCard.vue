<script setup lang="ts">
import type { SlotConfig } from '@/types'

defineProps<{
  slot: SlotConfig
  index: number
  color: string
  duration: number
  selected: boolean
}>()

defineEmits<{
  select: []
  updateStart: [value: number]
  updateDuration: [value: number]
}>()

function pct(value: number, total: number): string {
  return ((value / total) * 100) + '%'
}
</script>

<template>
  <div
    class="relative h-6 rounded cursor-pointer transition-colors select-none"
    :class="selected ? 'ring-1 ring-white/30' : ''"
    :style="{
      background: color,
      marginLeft: pct(slot.start_time, duration),
      width: pct(slot.duration, duration),
      opacity: 0.75,
    }"
    :title="`${slot.name}: ${slot.start_time.toFixed(1)}s - ${(slot.start_time + slot.duration).toFixed(1)}s`"
    @click="$emit('select')"
  >
    <span class="absolute inset-0 flex items-center px-2 text-[10px] text-zinc-950 font-medium truncate">
      {{ slot.name }}
    </span>
  </div>
</template>
