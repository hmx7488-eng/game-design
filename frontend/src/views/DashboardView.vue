<script setup lang="ts">
import { PhPlay, PhPlus, PhFolderOpen, PhClockCounterClockwise } from '@phosphor-icons/vue'
</script>

<template>
  <div class="space-y-8">
    <div>
      <h1 class="text-2xl font-semibold text-zinc-100">广告素材工厂</h1>
      <p class="text-zinc-400 mt-1">AI 驱动的游戏广告素材生成与合成工具</p>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
      <router-link to="/pipeline"
        class="bg-zinc-900 border border-zinc-800 rounded-lg p-6 hover:border-emerald-500/30 hover:bg-zinc-800/50 transition-colors group">
        <PhPlay :size="28" class="text-emerald-400 mb-3" />
        <h3 class="text-lg font-medium text-zinc-100">新建制作流程</h3>
        <p class="text-zinc-500 text-sm mt-1">上传游戏视频 + 参考片，一键生成广告素材</p>
      </router-link>

      <router-link to="/materials"
        class="bg-zinc-900 border border-zinc-800 rounded-lg p-6 hover:border-emerald-500/30 hover:bg-zinc-800/50 transition-colors group">
        <PhFolderOpen :size="28" class="text-sky-400 mb-3" />
        <h3 class="text-lg font-medium text-zinc-100">素材库</h3>
        <p class="text-zinc-500 text-sm mt-1">浏览和管理已生成的素材资源</p>
      </router-link>

      <router-link to="/history"
        class="bg-zinc-900 border border-zinc-800 rounded-lg p-6 hover:border-emerald-500/30 hover:bg-zinc-800/50 transition-colors group">
        <PhClockCounterClockwise :size="28" class="text-amber-400 mb-3" />
        <h3 class="text-lg font-medium text-zinc-100">历史记录</h3>
        <p class="text-zinc-500 text-sm mt-1">查看过往的制作任务和产出</p>
      </router-link>
    </div>
  </div>
</template>
