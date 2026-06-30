<script setup lang="ts">
import { onMounted } from 'vue'
import { useTaskStore } from '@/stores/tasks'
import { PhClock, PhCheckCircle, PhXCircle, PhSpinnerGap, PhStop } from '@phosphor-icons/vue'
import EmptyState from '@/components/common/EmptyState.vue'
import ErrorState from '@/components/common/ErrorState.vue'
import LoadingSkeleton from '@/components/common/LoadingSkeleton.vue'

const store = useTaskStore()

onMounted(() => store.fetchTasks())

async function cancelTask(taskId: string) {
  try {
    const res = await fetch(`/api/pipeline/${taskId}`, { method: 'DELETE' })
    if (res.ok) {
      await store.fetchTasks()
    }
  } catch (err) {
    console.error('Cancel error:', err)
  }
}

function statusIcon(status: string) {
  switch (status) {
    case 'completed': return PhCheckCircle
    case 'failed': return PhXCircle
    case 'running': return PhSpinnerGap
    case 'cancelled': return PhStop
    default: return PhClock
  }
}

function statusLabel(status: string): string {
  switch (status) {
    case 'completed': return '完成'
    case 'failed': return '失败'
    case 'running': return '运行中'
    case 'cancelled': return '已取消'
    default: return '等待中'
  }
}

function statusColor(status: string): { bg: string; text: string } {
  switch (status) {
    case 'completed': return { bg: 'bg-emerald-500/15', text: 'text-emerald-400' }
    case 'failed': return { bg: 'bg-rose-500/15', text: 'text-rose-400' }
    case 'running': return { bg: 'bg-sky-500/15', text: 'text-sky-400' }
    case 'cancelled': return { bg: 'bg-amber-500/15', text: 'text-amber-400' }
    default: return { bg: 'bg-zinc-800', text: 'text-zinc-400' }
  }
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-semibold text-zinc-100">历史记录</h1>
      <button
        @click="store.fetchTasks()"
        class="text-xs text-zinc-500 hover:text-zinc-300 transition-colors"
      >
        {{ store.tasks.length }} 条记录 &middot; 刷新
      </button>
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
            'text-amber-400': task.status === 'cancelled',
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
        <div class="flex items-center gap-2 shrink-0">
          <!-- Cancel button for running tasks -->
          <button
            v-if="task.status === 'running'"
            @click="cancelTask(task.task_id)"
            class="flex items-center gap-1 px-2.5 py-1 text-xs rounded-lg bg-rose-500/15 text-rose-400 hover:bg-rose-500/25 transition-colors active:scale-[0.98]"
          >
            <PhStop :size="12" />
            取消
          </button>

          <router-link
            v-if="task.status === 'running'"
            :to="`/pipeline/${task.task_id}`"
            class="text-xs text-zinc-500 hover:text-zinc-300 underline"
          >
            查看
          </router-link>

          <span
            :class="[
              'text-xs px-2 py-1 rounded-full',
              statusColor(task.status).bg,
              statusColor(task.status).text,
            ]"
          >
            {{ statusLabel(task.status) }}
          </span>
        </div>
      </div>
    </div>
  </div>
</template>
