<script setup lang="ts">
import { onMounted } from 'vue'
import { useTaskStore } from '@/stores/tasks'
import { PhClock, PhCheckCircle, PhXCircle, PhSpinnerGap } from '@phosphor-icons/vue'
import EmptyState from '@/components/common/EmptyState.vue'
import ErrorState from '@/components/common/ErrorState.vue'
import LoadingSkeleton from '@/components/common/LoadingSkeleton.vue'

const store = useTaskStore()

onMounted(() => store.fetchTasks())

function statusIcon(status: string) {
  switch (status) {
    case 'completed': return PhCheckCircle
    case 'failed': return PhXCircle
    case 'running': return PhSpinnerGap
    default: return PhClock
  }
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-semibold text-zinc-100">历史记录</h1>
      <span class="text-sm text-zinc-500">{{ store.tasks.length }} 条记录</span>
    </div>

    <LoadingSkeleton v-if="store.loading" />

    <EmptyState
      v-else-if="store.tasks.length === 0"
      title="暂无历史记录"
      description="完成制作流程后，任务记录将显示在这里。"
      action="前往制作流程"
      @action-click="$router.push('/pipeline')"
    />

    <div v-else class="space-y-2">
      <div
        v-for="task in store.tasks"
        :key="task.task_id"
        class="bg-zinc-900 border border-zinc-800 rounded-lg p-4 flex items-center gap-4"
      >
        <component
          :is="statusIcon(task.status)"
          :size="22"
          :class="{
            'text-emerald-400': task.status === 'completed',
            'text-rose-400': task.status === 'failed',
            'text-sky-400 animate-spin': task.status === 'running',
            'text-zinc-500': task.status === 'pending',
          }"
        />
        <div class="flex-1 min-w-0">
          <p class="text-sm text-zinc-200 font-medium truncate">
            {{ task.progress_message || task.task_id }}
          </p>
          <p class="text-xs text-zinc-500 mt-0.5">
            {{ task.phase }} &middot; {{ task.created_at ? new Date(task.created_at).toLocaleString() : '' }}
          </p>
        </div>
        <div class="text-right shrink-0">
          <span
            :class="[
              'text-xs px-2 py-1 rounded-full',
              task.status === 'completed' ? 'bg-emerald-500/15 text-emerald-400' :
              task.status === 'failed' ? 'bg-rose-500/15 text-rose-400' :
              'bg-zinc-800 text-zinc-400',
            ]"
          >
            {{ task.status === 'completed' ? '完成' : task.status === 'failed' ? '失败' : task.status === 'running' ? '运行中' : '等待中' }}
          </span>
        </div>
      </div>
    </div>
  </div>
</template>
