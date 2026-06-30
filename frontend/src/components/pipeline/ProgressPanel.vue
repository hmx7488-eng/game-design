<script setup lang="ts">
import { computed, onMounted, onUnmounted } from 'vue'
import { usePipelineStore } from '@/stores/pipeline'
import { PhSpinnerGap, PhCheckCircle, PhXCircle, PhStop } from '@phosphor-icons/vue'

const props = defineProps<{ taskId: string }>()
const emit = defineEmits<{ done: []; error: [message: string] }>()

const store = usePipelineStore()

onMounted(() => {
  store.connectWebSocket(props.taskId, (event) => {
    if (event.event === 'complete') {
      setTimeout(() => emit('done'), 1500)
    }
    if (event.event === 'cancelled') {
      setTimeout(() => emit('done'), 1500)
    }
    if (event.event === 'error') {
      emit('error', event.message || '未知错误')
      setTimeout(() => emit('done'), 3000)
    }
  })
})

onUnmounted(() => store.disconnect())

const phases = [
  { key: 'analyze', label: '分析参考视频', icon: '\u{1F50D}' },
  { key: 'generate', label: '生成AI素材', icon: '\u{1F3A8}' },
  { key: 'animate', label: '动画化素材', icon: '\u{2728}' },
  { key: 'compose', label: '合成最终视频', icon: '\u{1F3AC}' },
]

const currentPhaseIndex = computed(() => {
  if (!store.currentTask.phase) return -1
  return phases.findIndex(p => p.key === store.currentTask.phase)
})

function isPhaseActive(key: string): boolean {
  return store.currentTask.phase === key
}

function isPhaseCompleted(phaseIndex: number): boolean {
  return currentPhaseIndex.value >= 0 && currentPhaseIndex.value > phaseIndex
}

const isRunning = computed(() =>
  store.currentTask.status === 'running' || store.currentTask.status === 'pending'
)

const isCancelled = computed(() => store.currentTask.status === 'cancelled')

async function handleCancel() {
  await store.cancelTask(props.taskId)
}

function statusText(): string {
  switch (store.currentTask.status) {
    case 'completed': return '制作完成'
    case 'failed': return '制作失败'
    case 'cancelled': return '已取消'
    default: return '处理中...'
  }
}
</script>

<template>
  <div class="space-y-6">
    <h2 class="text-xl font-semibold text-zinc-100">制作进度</h2>

    <div class="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
      <!-- Phase indicators -->
      <div class="space-y-3 mb-6">
        <div v-for="(p, i) in phases" :key="p.key" class="flex items-center gap-3">
          <div
            :class="[
              'w-8 h-8 rounded-lg flex items-center justify-center text-sm shrink-0',
              isPhaseActive(p.key)
                ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 animate-pulse'
                : isPhaseCompleted(i)
                  ? 'bg-emerald-500/10 text-emerald-400'
                  : 'bg-zinc-800 text-zinc-600',
            ]"
          >
            {{ p.icon }}
          </div>
          <span
            :class="[
              'text-sm',
              isPhaseActive(p.key)
                ? 'text-emerald-400 font-medium'
                : isPhaseCompleted(i)
                  ? 'text-zinc-400'
                  : 'text-zinc-500',
            ]"
          >
            {{ p.label }}
          </span>
        </div>
      </div>

      <!-- Progress bar -->
      <div class="mb-4">
        <div class="flex justify-between text-sm mb-1.5">
          <span class="text-zinc-300 font-medium">
            {{ store.currentTask.progress_message || '等待开始...' }}
          </span>
          <span class="text-zinc-500">{{ Math.round(store.currentTask.progress) }}%</span>
        </div>
        <div class="w-full bg-zinc-800 rounded-full h-2 overflow-hidden">
          <div
            :class="[
              'h-full rounded-full transition-all duration-500 ease-out',
              isCancelled ? 'bg-amber-500' : 'bg-emerald-500',
            ]"
            :style="{ width: store.currentTask.progress + '%' }"
          />
        </div>
      </div>

      <!-- Status -->
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-2 text-sm">
          <PhSpinnerGap v-if="isRunning" :size="16" class="text-emerald-400 animate-spin" />
          <PhCheckCircle v-else-if="store.currentTask.status === 'completed'" :size="16" class="text-emerald-400" />
          <PhXCircle v-else-if="store.currentTask.status === 'failed'" :size="16" class="text-rose-400" />
          <PhStop v-else-if="isCancelled" :size="16" class="text-amber-400" />
          <span
            :class="{
              'text-emerald-400': store.currentTask.status === 'completed',
              'text-rose-400': store.currentTask.status === 'failed',
              'text-amber-400': isCancelled,
              'text-zinc-400': isRunning,
            }"
          >
            {{ statusText() }}
          </span>
        </div>

        <!-- Cancel button -->
        <button
          v-if="isRunning"
          @click="handleCancel"
          class="flex items-center gap-1.5 px-3 py-1.5 bg-rose-500/15 text-rose-400 text-sm rounded-lg hover:bg-rose-500/25 transition-colors active:scale-[0.98]"
        >
          <PhStop :size="14" />
          取消任务
        </button>
      </div>

      <!-- Error message -->
      <div v-if="store.currentTask.error_message" class="mt-4 p-3 bg-rose-500/10 border border-rose-500/20 rounded-lg">
        <p class="text-sm text-rose-400">{{ store.currentTask.error_message }}</p>
      </div>

      <!-- Cancelled message -->
      <div v-if="isCancelled" class="mt-4 p-3 bg-amber-500/10 border border-amber-500/20 rounded-lg">
        <p class="text-sm text-amber-400">任务已被取消。已完成的素材仍保留在素材库中。</p>
      </div>
    </div>
  </div>
</template>
