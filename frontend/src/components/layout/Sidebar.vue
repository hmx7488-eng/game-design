<script setup lang="ts">
import { useRoute } from 'vue-router'
import {
  PhHouse,
  PhVideoCamera,
  PhSlidersHorizontal,
  PhFolderOpen,
  PhFrameCorners,
  PhFilmStrip,
  PhClockCounterClockwise,
} from '@phosphor-icons/vue'

const links = [
  { to: '/', label: '仪表盘', icon: PhHouse },
  { to: '/pipeline', label: '制作流程', icon: PhVideoCamera },
  { to: '/editor', label: '模板编辑', icon: PhSlidersHorizontal },
  { to: '/materials', label: '素材库', icon: PhFolderOpen },
  { to: '/borders', label: '边框管理', icon: PhFrameCorners },
  { to: '/outputs', label: '合成视频', icon: PhFilmStrip },
  { to: '/history', label: '历史记录', icon: PhClockCounterClockwise },
]

const route = useRoute()
const isActive = (path: string) => route.path.startsWith(path)
</script>

<template>
  <aside class="w-56 shrink-0 bg-zinc-900 border-r border-zinc-800 flex flex-col">
    <div class="h-14 flex items-center px-4 border-b border-zinc-800">
      <span class="font-semibold text-emerald-400 text-sm tracking-wide">
        广告素材工厂
      </span>
    </div>
    <nav class="flex-1 py-3 space-y-0.5">
      <router-link
        v-for="link in links"
        :key="link.to"
        :to="link.to"
        :class="[
          'flex items-center gap-3 px-4 py-2.5 text-sm rounded-lg mx-2 transition-colors',
          isActive(link.to)
            ? 'bg-emerald-500/15 text-emerald-400'
            : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800/60',
        ]"
      >
        <component :is="link.icon" :size="18" :weight="'regular'" />
        {{ link.label }}
      </router-link>
    </nav>
    <div class="px-4 py-3 border-t border-zinc-800 text-xs text-zinc-500">
      libtv-cli
    </div>
  </aside>
</template>
