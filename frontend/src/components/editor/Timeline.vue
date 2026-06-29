<script setup lang="ts">
import type { SlotConfig } from '@/types'
import SlotCard from './SlotCard.vue'

defineProps<{
  slots: SlotConfig[]
  duration: number
  selectedIndex: number
}>()

defineEmits<{
  select: [index: number]
  update: [index: number, field: string, value: number]
}>()

const slotColors: Record<string, string> = {
  screen: '#10b981',
  normal: '#38bdf8',
  overlay: '#f59e0b',
  soft_light: '#a78bfa',
}
</script>

<template>
  <div class="shrink-0 bg-zinc-900 border border-zinc-800 rounded-lg p-4">
    <h3 class="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-3">时间轴</h3>

    <div class="relative h-32 overflow-x-auto">
      <!-- Time ruler -->
      <div class="flex text-[10px] text-zinc-600 mb-1.5">
        <div
          v-for="t in Math.ceil(duration)"
          :key="t"
          class="shrink-0"
          :style="{ width: (100 / Math.ceil(duration)) + '%' }"
        >
          {{ t }}s
        </div>
      </div>

      <!-- Slot tracks -->
      <div class="space-y-1.5">
        <SlotCard
          v-for="(slot, i) in slots"
          :key="i"
          :slot="slot"
          :index="i"
          :color="slotColors[slot.blend_mode] || '#71717a'"
          :duration="duration"
          :selected="i === selectedIndex"
          @select="$emit('select', i)"
          @update-start="(v) => $emit('update', i, 'start_time', v)"
          @update-duration="(v) => $emit('update', i, 'duration', v)"
        />
      </div>
    </div>
  </div>
</template>
