<script setup lang="ts">
import { PhFolder, PhShapes, PhSticker, PhTextT, PhSelectionBackground, PhDotsThree } from '@phosphor-icons/vue'

const categories = [
  { key: 'effect', label: '特效', icon: PhShapes, count: 0 },
  { key: 'sticker', label: '贴纸', icon: PhSticker, count: 0 },
  { key: 'text_animation', label: '文字动画', icon: PhTextT, count: 0 },
  { key: 'overlay', label: '蒙层', icon: PhSelectionBackground, count: 0 },
  { key: 'other', label: '其他', icon: PhDotsThree, count: 0 },
]

defineProps<{
  activeType: string
  activeCategory: string
}>()

const emit = defineEmits<{
  selectType: [type: string]
  selectCategory: [category: string]
}>()
</script>

<template>
  <div class="w-52 shrink-0 bg-zinc-900 border border-zinc-800 rounded-lg p-3 h-fit">
    <h3 class="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-2">素材分类</h3>

    <!-- Type filter -->
    <button
      v-for="cat in categories"
      :key="cat.key"
      @click="emit('selectType', activeType === cat.key ? '' : cat.key)"
      :class="[
        'w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition-colors text-left',
        activeType === cat.key
          ? 'bg-emerald-500/15 text-emerald-400'
          : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800',
      ]"
    >
      <component :is="cat.icon" :size="16" />
      <span class="flex-1">{{ cat.label }}</span>
    </button>

    <div class="mt-3 pt-3 border-t border-zinc-800">
      <label class="text-xs font-semibold text-zinc-500 uppercase tracking-wider">搜索</label>
      <input
        :value="activeCategory"
        @input="emit('selectCategory', ($event.target as HTMLInputElement).value)"
        placeholder="按名称筛选..."
        class="w-full mt-1.5 px-3 py-1.5 bg-zinc-800 border border-zinc-700 rounded-lg text-sm text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-emerald-500/50"
      />
    </div>
  </div>
</template>
