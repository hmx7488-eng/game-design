<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { usePipelineStore } from '@/stores/pipeline'
import { PhSpinnerGap, PhCheckCircle, PhWarning, PhXCircle } from '@phosphor-icons/vue'

const props = defineProps<{ taskId: string }>()
const emit = defineEmits<{ done: [] }>()

const store = usePipelineStore()

onMounted(() => {
  store.connectWebSocket(props.taskId, (event) => {
    if (event.event === 'complete' || event.event === 'error') {
      setTimeout(() => emit('done'), 1500)
    }
  })
})

onUnmounted(() => store.disconnect())

const phases = [
  { key: 'analyze', label: '分析参考视频', icon: '🔍' },
  { key: 'generate', label: '生成AI素材', icon: '🎨' },
  { key: 'animate', label: '动画化素材', icon: '✨' },
  { key: 'compose', label: '合成最终视频', icon: '🎬' },
]
</script>

<template>
  <div class="space-y-6">
    <h2 class="text-xl font-semibold text-zinc-100">制作进度</h2>

    <div class="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
      <!-- Phase indicators -->
      <div class="space-y-3 mb-6">
        <div v-for="p in phases" :key="p.key" class="flex items-center gap-3">
          <div
            :class="[
              'w-8 h-8 rounded-lg flex items-center justify-center text-sm shrink-0',
              store.currentTask.phase === p.key
                ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 animate-pulse'
                : (phases.indexOf(phases.find(x=>x.key===store.currentTask.phase)!) > phases.indexOf(p))
                  ? 'bg-emerald-500/10 text-emerald-400'
                  : 'bg-zinc-800 text-zinc-600',
            ]"
          >
            {{ p.icon }}
          </div>
          <span
            :class="[
              'text-sm',
              store.currentTask.phase === p.key
                ? 'text-emerald-400 font-medium'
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
          <span class="text-zinc-300 font-medium">{{ store.currentTask.progress_message || '等待开始...' }}</span>
          <span class="text-zinc-500">{{ Math.round(store.currentTask.progress) }}%</span>
        </div>
        <div class="w-full bg-zinc-800 rounded-full h-2 overflow-hidden">
          <div
            class="h-full bg-emerald-500 rounded-full transition-all duration-500 ease-out"
            :style="{ width: store.currentTask.progress + '%' }"
          />
        </div>
      </div>

      <!-- Status -->
      <div class="flex items-center gap-2 text-sm">
        <PhSpinnerGap v-if="store.currentTask.status === 'running'" :size="16" class="text-emerald-400 animate-spin" />
        <PhCheckCircle v-else-if="store.currentTask.status === 'completed'" :size="16" class="text-emerald-400" />
        <PhXCircle v-else-if="store.currentTask.status === 'failed'" :size="16" class="text-rose-400" />
        <span
          :class="{
            'text-emerald-400': store.currentTask.status === 'completed',
            'text-rose-400': store.currentTask.status === 'failed',
            'text-zinc-400': store.currentTask.status === 'running' || store.currentTask.status === 'pending',
          }"
        >
          {{ store.currentTask.status === 'completed' ? '制作完成' :
             store.currentTask.status === 'failed' ? '制作失败' : '处理中...' }}
        </span>
      </div>

      <!-- Error message -->
      <div v-if="store.currentTask.error_message" class="mt-4 p-3 bg-rose-500/10 border border-rose-500/20 rounded-lg">
        <p class="text-sm text-rose-400">{{ store.currentTask.error_message }}</p>
      </div>
    </div>
  </div>
</template>
