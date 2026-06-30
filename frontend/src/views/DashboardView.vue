<script setup lang="ts">
import { onMounted, ref } from 'vue'
import {
  PhPlay, PhFolderOpen, PhClockCounterClockwise,
  PhCheckCircle, PhXCircle, PhSpinnerGap, PhDatabase,
  PhSlidersHorizontal, PhFrameCorners, PhChartBar,
} from '@phosphor-icons/vue'

interface DashboardStats {
  tasks: { total: number; completed: number; failed: number; running: number }
  materials: { total: number; by_type: Record<string, number> }
  templates: number
  borders: number
  recent_tasks: Array<{
    task_id: string
    status: string
    phase: string | null
    progress_message: string | null
    created_at: string | null
  }>
}

const stats = ref<DashboardStats | null>(null)
const loading = ref(true)
const error = ref('')

async function fetchStats() {
  loading.value = true
  error.value = ''
  try {
    const res = await fetch('/api/stats')
    if (!res.ok) throw new Error('无法加载统计数据')
    stats.value = await res.json()
  } catch (e: any) {
    error.value = e.message || '加载失败'
  } finally {
    loading.value = false
  }
}

onMounted(fetchStats)

const statCards = [
  { label: '总任务', value: () => stats.value?.tasks.total ?? 0, icon: PhChartBar, color: 'text-zinc-300' },
  { label: '已完成', value: () => stats.value?.tasks.completed ?? 0, icon: PhCheckCircle, color: 'text-emerald-400' },
  { label: '运行中', value: () => stats.value?.tasks.running ?? 0, icon: PhSpinnerGap, color: 'text-sky-400' },
  { label: '素材总数', value: () => stats.value?.materials.total ?? 0, icon: PhFolderOpen, color: 'text-amber-400' },
  { label: '模板', value: () => stats.value?.templates ?? 0, icon: PhSlidersHorizontal, color: 'text-violet-400' },
  { label: '边框', value: () => stats.value?.borders ?? 0, icon: PhFrameCorners, color: 'text-rose-400' },
]

function statusIcon(status: string) {
  switch (status) {
    case 'completed': return PhCheckCircle
    case 'failed': return PhXCircle
    case 'running': return PhSpinnerGap
    default: return PhClockCounterClockwise
  }
}

function statusLabel(status: string): string {
  switch (status) {
    case 'completed': return '完成'
    case 'failed': return '失败'
    case 'running': return '运行中'
    default: return '等待中'
  }
}
</script>

<template>
  <div class="space-y-8">
    <div>
      <h1 class="text-2xl font-semibold text-zinc-100">广告素材工厂</h1>
      <p class="text-zinc-400 mt-1">AI 驱动的游戏广告素材生成与合成工具</p>
    </div>

    <!-- Loading skeleton -->
    <div v-if="loading" class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
      <div v-for="i in 6" :key="i" class="bg-zinc-900 border border-zinc-800 rounded-lg p-4 animate-pulse">
        <div class="h-4 bg-zinc-800 rounded w-16 mb-3" />
        <div class="h-8 bg-zinc-800 rounded w-10" />
      </div>
    </div>

    <p v-else-if="error" class="bg-rose-500/10 border border-rose-500/20 rounded-lg p-4 text-sm text-rose-400">
      {{ error }}
      <button @click="fetchStats" class="ml-3 underline hover:text-rose-300">重试</button>
    </p>

    <template v-else-if="stats">
      <!-- Stat cards -->
      <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <div
          v-for="card in statCards"
          :key="card.label"
          class="bg-zinc-900 border border-zinc-800 rounded-lg p-4 hover:border-zinc-700 transition-colors"
        >
          <div class="flex items-center gap-2 mb-2">
            <component :is="card.icon" :size="16" :class="card.color" />
            <span class="text-xs text-zinc-500">{{ card.label }}</span>
          </div>
          <p class="text-2xl font-semibold text-zinc-100">{{ card.value() }}</p>
        </div>
      </div>

      <!-- Material type breakdown -->
      <div v-if="stats.materials.by_type && Object.keys(stats.materials.by_type).length > 0" class="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
        <h3 class="text-sm font-semibold text-zinc-400 uppercase tracking-wider mb-3">素材分类分布</h3>
        <div class="flex flex-wrap gap-3">
          <span
            v-for="(count, type) in stats.materials.by_type"
            :key="type"
            class="px-3 py-1.5 bg-zinc-800 rounded-lg text-sm"
          >
            <span class="text-zinc-400">{{ type }}:</span>
            <span class="text-zinc-200 ml-1.5 font-medium">{{ count }}</span>
          </span>
        </div>
      </div>

      <!-- Recent tasks + Shortcuts -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <!-- Recent tasks -->
        <div class="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
          <div class="flex items-center justify-between mb-4">
            <h3 class="text-sm font-semibold text-zinc-400 uppercase tracking-wider">最近任务</h3>
            <router-link to="/history" class="text-xs text-emerald-400 hover:text-emerald-300">查看全部</router-link>
          </div>
          <div v-if="stats.recent_tasks.length === 0" class="text-sm text-zinc-500 text-center py-6">
            暂无任务记录
          </div>
          <div v-else class="space-y-2">
            <div
              v-for="task in stats.recent_tasks"
              :key="task.task_id"
              class="flex items-center gap-3 p-2.5 rounded-lg hover:bg-zinc-800/50 transition-colors"
            >
              <component
                :is="statusIcon(task.status)"
                :size="16"
                :class="{
                  'text-emerald-400': task.status === 'completed',
                  'text-rose-400': task.status === 'failed',
                  'text-sky-400': task.status === 'running',
                  'text-zinc-500': task.status === 'pending',
                }"
              />
              <div class="flex-1 min-w-0">
                <p class="text-sm text-zinc-300 truncate">{{ task.progress_message || task.task_id }}</p>
                <p class="text-xs text-zinc-500">{{ task.created_at ? new Date(task.created_at).toLocaleString() : '' }}</p>
              </div>
              <span class="text-xs px-2 py-0.5 rounded-full bg-zinc-800 text-zinc-400">
                {{ statusLabel(task.status) }}
              </span>
            </div>
          </div>
        </div>

        <!-- Quick actions -->
        <div class="space-y-4">
          <router-link to="/pipeline"
            class="flex items-center gap-4 bg-zinc-900 border border-zinc-800 rounded-lg p-5 hover:border-emerald-500/30 hover:bg-zinc-800/50 transition-colors group">
            <div class="w-10 h-10 rounded-lg bg-emerald-500/15 flex items-center justify-center shrink-0">
              <PhPlay :size="22" class="text-emerald-400" />
            </div>
            <div>
              <h3 class="text-sm font-medium text-zinc-100">新建制作流程</h3>
              <p class="text-xs text-zinc-500 mt-0.5">上传游戏视频 + 参考片，一键生成广告素材</p>
            </div>
          </router-link>

          <router-link to="/materials"
            class="flex items-center gap-4 bg-zinc-900 border border-zinc-800 rounded-lg p-5 hover:border-sky-500/30 hover:bg-zinc-800/50 transition-colors group">
            <div class="w-10 h-10 rounded-lg bg-sky-500/15 flex items-center justify-center shrink-0">
              <PhFolderOpen :size="22" class="text-sky-400" />
            </div>
            <div>
              <h3 class="text-sm font-medium text-zinc-100">素材库</h3>
              <p class="text-xs text-zinc-500 mt-0.5">浏览和管理已生成的 {{ stats.materials.total }} 个素材</p>
            </div>
          </router-link>

          <router-link to="/editor"
            class="flex items-center gap-4 bg-zinc-900 border border-zinc-800 rounded-lg p-5 hover:border-violet-500/30 hover:bg-zinc-800/50 transition-colors group">
            <div class="w-10 h-10 rounded-lg bg-violet-500/15 flex items-center justify-center shrink-0">
              <PhSlidersHorizontal :size="22" class="text-violet-400" />
            </div>
            <div>
              <h3 class="text-sm font-medium text-zinc-100">模板编辑器</h3>
              <p class="text-xs text-zinc-500 mt-0.5">编辑合成模板、调整时间轴和参数</p>
            </div>
          </router-link>
        </div>
      </div>
    </template>
  </div>
</template>
