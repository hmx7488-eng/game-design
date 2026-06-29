<script setup lang="ts">
import type { SlotConfig } from '@/types'

defineProps<{ slot: SlotConfig; index: number }>()
defineEmits<{ update: [field: string, value: any] }>()

const blendModes = ['screen', 'normal', 'overlay', 'soft_light']
const regions = [
  'top-bar', 'bottom-bar', 'left-strip', 'right-strip',
  'window-center', 'window-top-left', 'window-top-right',
  'window-bottom-left', 'window-bottom-right',
]
</script>

<template>
  <div class="bg-zinc-900 border border-zinc-800 rounded-lg p-4 space-y-4">
    <h3 class="text-sm font-semibold text-zinc-300">{{ slot.name }}</h3>

    <div>
      <label class="block text-xs text-zinc-500 mb-1">混合模式</label>
      <select
        :value="slot.blend_mode"
        @change="$emit('update', 'blend_mode', ($event.target as HTMLSelectElement).value)"
        class="w-full bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-1.5 text-sm text-zinc-200 focus:outline-none focus:border-emerald-500/50"
      >
        <option v-for="bm in blendModes" :key="bm" :value="bm">{{ bm }}</option>
      </select>
    </div>

    <div>
      <label class="block text-xs text-zinc-500 mb-1">区域位置</label>
      <select
        :value="slot.region"
        @change="$emit('update', 'region', ($event.target as HTMLSelectElement).value)"
        class="w-full bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-1.5 text-sm text-zinc-200 focus:outline-none focus:border-emerald-500/50"
      >
        <option v-for="r in regions" :key="r" :value="r">{{ r }}</option>
      </select>
    </div>

    <div>
      <label class="block text-xs text-zinc-500 mb-1">
        缩放 <span class="text-zinc-600">({{ slot.scale.toFixed(2) }})</span>
      </label>
      <input
        type="range"
        min="0.05"
        max="1.5"
        step="0.01"
        :value="slot.scale"
        @input="$emit('update', 'scale', parseFloat(($event.target as HTMLInputElement).value))"
        class="w-full accent-emerald-500"
      />
    </div>

    <div>
      <label class="block text-xs text-zinc-500 mb-1">
        透明度 <span class="text-zinc-600">({{ slot.alpha.toFixed(2) }})</span>
      </label>
      <input
        type="range"
        min="0"
        max="1"
        step="0.01"
        :value="slot.alpha"
        @input="$emit('update', 'alpha', parseFloat(($event.target as HTMLInputElement).value))"
        class="w-full accent-emerald-500"
      />
    </div>

    <div class="grid grid-cols-2 gap-2">
      <div>
        <label class="block text-xs text-zinc-500 mb-1">X 偏移</label>
        <input
          type="number"
          :value="slot.offset_x || 0"
          @input="$emit('update', 'offset_x', parseInt(($event.target as HTMLInputElement).value) || 0)"
          class="w-full bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-1.5 text-sm text-zinc-200 focus:outline-none focus:border-emerald-500/50"
        />
      </div>
      <div>
        <label class="block text-xs text-zinc-500 mb-1">Y 偏移</label>
        <input
          type="number"
          :value="slot.offset_y || 0"
          @input="$emit('update', 'offset_y', parseInt(($event.target as HTMLInputElement).value) || 0)"
          class="w-full bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-1.5 text-sm text-zinc-200 focus:outline-none focus:border-emerald-500/50"
        />
      </div>
    </div>

    <div>
      <label class="block text-xs text-zinc-500 mb-1">分类筛选</label>
      <input
        :value="slot.category_filter"
        @input="$emit('update', 'category_filter', ($event.target as HTMLInputElement).value)"
        placeholder="输入素材分类名..."
        class="w-full bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-1.5 text-sm text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-emerald-500/50"
      />
    </div>
  </div>
</template>
