<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { PhUpload, PhGear, PhChartBar, PhCheckCircle } from '@phosphor-icons/vue'
import UploadStep from './UploadStep.vue'
import ConfigStep from './ConfigStep.vue'
import ProgressPanel from './ProgressPanel.vue'
import OutputPreview from './OutputPreview.vue'

const props = defineProps<{ initialTaskId?: string }>()

const steps = [
  { key: 'upload', label: '上传', icon: PhUpload },
  { key: 'config', label: '配置', icon: PhGear },
  { key: 'progress', label: '进度', icon: PhChartBar },
  { key: 'output', label: '完成', icon: PhCheckCircle },
]

const currentStep = ref(props.initialTaskId ? 'progress' : 'upload')
const taskId = ref(props.initialTaskId || '')
const error = ref('')

const files = ref<{ game: File | null; ref: File | null }>({ game: null, ref: null })

const config = ref({
  visionModel: 'qwen-vl-max',
  imageModel: 'qwen-image-2.0-pro',
  imageSize: '1024*1024',
  animate: false,
})

const currentStepIndex = computed(() => steps.findIndex(s => s.key === currentStep.value))

onMounted(async () => {
  if (props.initialTaskId) {
    // Restore existing task progress
    try {
      const res = await fetch(`/api/tasks/${props.initialTaskId}`)
      const t = await res.json()
      if (t.status === 'completed') {
        currentStep.value = 'output'
      } else if (t.status === 'failed') {
        error.value = t.error_message || '任务失败'
      }
    } catch {
      error.value = '无法加载任务状态'
      currentStep.value = 'upload'
    }
  }
})

async function onSubmitPipeline() {
  if (!files.value.game || !files.value.ref) {
    error.value = '请先上传游戏视频和参考视频'
    return
  }
  error.value = ''
  try {
    const form = new FormData()
    form.append('game_video', files.value.game)
    form.append('ref_video', files.value.ref)
    form.append('config', JSON.stringify(config.value))

    const res = await fetch('/api/pipeline', { method: 'POST', body: form })
    if (!res.ok) throw new Error('启动失败')
    const data = await res.json()
    taskId.value = data.task_id
    currentStep.value = 'progress'
  } catch (e: any) {
    error.value = e.message || '启动失败'
  }
}

function onConfigSubmit() {
  currentStep.value = 'progress'
  onSubmitPipeline()
}

function onDone() {
  currentStep.value = 'output'
}

function restart() {
  currentStep.value = 'upload'
  taskId.value = ''
  files.value = { game: null, ref: null }
  error.value = ''
}

function isStepCompleted(i: number): boolean {
  return currentStepIndex.value > i
}

function isStepActive(key: string): boolean {
  return currentStep.value === key
}
</script>

<template>
  <div class="max-w-2xl mx-auto">
    <!-- Step indicator -->
    <div class="flex items-center justify-center gap-2 mb-8">
      <template v-for="(step, i) in steps" :key="step.key">
        <div class="flex items-center gap-2">
          <div
            :class="[
              'flex items-center justify-center w-8 h-8 rounded-lg text-sm font-medium transition-colors',
              isStepActive(step.key)
                ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                : isStepCompleted(i)
                  ? 'bg-emerald-500/10 text-emerald-500/60'
                  : 'bg-zinc-800 text-zinc-600',
            ]"
          >
            <component :is="step.icon" :size="16" />
          </div>
          <span
            :class="[
              'text-xs',
              isStepActive(step.key) ? 'text-zinc-200' : 'text-zinc-600',
            ]"
          >
            {{ step.label }}
          </span>
        </div>
        <div v-if="i < steps.length - 1" class="w-6 h-px bg-zinc-700" />
      </template>
    </div>

    <!-- Error banner -->
    <p v-if="error" class="text-sm text-rose-400 mb-4 bg-rose-500/10 border border-rose-500/20 rounded-lg p-3">
      {{ error }}
    </p>

    <!-- Upload Step -->
    <UploadStep
      v-if="currentStep === 'upload'"
      :files="files"
      @next="currentStep = 'config'"
    />

    <!-- Config Step -->
    <ConfigStep
      v-else-if="currentStep === 'config'"
      :config="config"
      @back="currentStep = 'upload'"
      @submit="onConfigSubmit"
    />

    <!-- Progress -->
    <ProgressPanel
      v-else-if="currentStep === 'progress'"
      :task-id="taskId"
      @done="onDone"
      @error="(msg: string) => error = msg"
    />

    <!-- Output -->
    <OutputPreview
      v-else-if="currentStep === 'output'"
      :task-id="taskId"
      @restart="restart"
    />
  </div>
</template>
