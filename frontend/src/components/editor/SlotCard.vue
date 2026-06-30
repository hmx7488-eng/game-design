<script setup lang="ts">
import { ref } from 'vue'
import type { SlotConfig } from '@/types'

const props = defineProps<{
  slot: SlotConfig
  index: number
  color: string
  duration: number
  selected: boolean
}>()

const emit = defineEmits<{
  select: []
  updateStart: [value: number]
  updateDuration: [value: number]
}>()

const dragging = ref(false)
const dragStartX = ref(0)
const dragStartTime = ref(0)

function pct(value: number, total: number): string {
  return ((value / total) * 100) + '%'
}

function pxToTime(px: number, containerWidth: number): number {
  return (px / containerWidth) * props.duration
}

function onMouseDown(e: MouseEvent) {
  emit('select')
  dragging.value = true
  dragStartX.value = e.clientX
  dragStartTime.value = props.slot.start_time
  document.addEventListener('mousemove', onMouseMove)
  document.addEventListener('mouseup', onMouseUp)
}

function onMouseMove(e: MouseEvent) {
  if (!dragging.value) return
  const dx = e.clientX - dragStartX.value
  const el = e.target as HTMLElement
  const container = el.closest('.slot-track-container') as HTMLElement
  if (!container) return
  const dt = pxToTime(dx, container.clientWidth)
  const newStart = Math.max(0, Math.min(props.duration - props.slot.duration, dragStartTime.value + dt))
  emit('updateStart', parseFloat(newStart.toFixed(2)))
}

function onMouseUp() {
  dragging.value = false
  document.removeEventListener('mousemove', onMouseMove)
  document.removeEventListener('mouseup', onMouseUp)
}

// Right-edge resize
const resizing = ref(false)
const resizeStartX = ref(0)
const resizeStartDuration = ref(0)

function onResizeMouseDown(e: MouseEvent) {
  e.stopPropagation()
  emit('select')
  resizing.value = true
  resizeStartX.value = e.clientX
  resizeStartDuration.value = props.slot.duration
  document.addEventListener('mousemove', onResizeMove)
  document.addEventListener('mouseup', onResizeUp)
}

function onResizeMove(e: MouseEvent) {
  if (!resizing.value) return
  const dx = e.clientX - resizeStartX.value
  const el = e.target as HTMLElement
  const container = el.closest('.slot-track-container') as HTMLElement
  if (!container) return
  const dt = pxToTime(dx, container.clientWidth)
  const newDur = Math.max(0.1, Math.min(props.duration - props.slot.start_time, resizeStartDuration.value + dt))
  emit('updateDuration', parseFloat(newDur.toFixed(2)))
}

function onResizeUp() {
  resizing.value = false
  document.removeEventListener('mousemove', onResizeMove)
  document.removeEventListener('mouseup', onResizeUp)
}
</script>

<template>
  <div class="slot-track-container relative h-6">
    <div
      class="relative h-6 rounded cursor-pointer transition-colors select-none group"
      :class="[
        selected ? 'ring-1 ring-white/30' : '',
        dragging ? 'opacity-90' : '',
      ]"
      :style="{
        background: color,
        marginLeft: pct(slot.start_time, duration),
        width: pct(slot.duration, duration),
        opacity: dragging ? 0.9 : 0.75,
      }"
      :title="`${slot.name}: ${slot.start_time.toFixed(1)}s - ${(slot.start_time + slot.duration).toFixed(1)}s`"
      @mousedown="onMouseDown"
      @click="$emit('select')"
    >
      <span class="absolute inset-0 flex items-center px-2 text-[10px] text-zinc-950 font-medium truncate pointer-events-none">
        {{ slot.name }}
      </span>
      <!-- Right edge resize handle -->
      <div
        class="absolute right-0 top-0 bottom-0 w-2 cursor-ew-resize bg-white/0 hover:bg-white/20 rounded-r"
        @mousedown="onResizeMouseDown"
      />
    </div>
  </div>
</template>
