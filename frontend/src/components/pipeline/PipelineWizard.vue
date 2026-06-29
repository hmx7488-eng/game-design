<script setup lang="ts">
import { ref } from 'vue'
import { PhUpload, PhGear, PhChartBar, PhCheckCircle } from '@phosphor-icons/vue'

const steps = [
  { key: 'upload', label: '上传', icon: PhUpload },
  { key: 'config', label: '配置', icon: PhGear },
  { key: 'progress', label: '进度', icon: PhChartBar },
  { key: 'output', label: '完成', icon: PhCheckCircle },
]

const currentStep = ref('upload')
const taskId = ref('')
const config = ref({ animate: false })

function onUploaded(tid: string) {
  taskId.value = tid
  currentStep.value = 'progress'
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
              currentStep === step.key
                ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                : ['upload','config'].includes(currentStep) && steps.indexOf(steps.find(s=>s.key===currentStep)!) > i
                  ? 'bg-emerald-500/10 text-emerald-500/60'
                  : 'bg-zinc-800 text-zinc-600',
            ]"
          >
            <component :is="step.icon" :size="16" />
          </div>
          <span
            :class="[
              'text-xs',
              currentStep === step.key ? 'text-zinc-200' : 'text-zinc-600',
            ]"
          >
            {{ step.label }}
          </span>
        </div>
        <div v-if="i < steps.length - 1" class="w-6 h-px bg-zinc-700" />
      </template>
    </div>

    <!-- Upload Step -->
    <UploadStep
      v-if="currentStep === 'upload'"
      @next="currentStep = 'config'"
    />

    <!-- Config Step -->
    <ConfigStep
      v-else-if="currentStep === 'config'"
      :config="config"
      @back="currentStep = 'upload'"
      @submit="onUploaded"
    />

    <!-- Progress -->
    <ProgressPanel
      v-else-if="currentStep === 'progress'"
      :task-id="taskId"
      @done="currentStep = 'output'"
    />

    <!-- Output -->
    <OutputPreview
      v-else-if="currentStep === 'output'"
      :task-id="taskId"
      @restart="currentStep = 'upload'; taskId = ''"
    />
  </div>
</template>
