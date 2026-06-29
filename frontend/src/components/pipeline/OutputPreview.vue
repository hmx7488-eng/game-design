<script setup lang="ts">
import { usePipelineStore } from '@/stores/pipeline'
import { PhDownload, PhArrowLeft } from '@phosphor-icons/vue'

defineProps<{ taskId: string }>()
defineEmits<{ restart: [] }>()

const store = usePipelineStore()
</script>

<template>
  <div class="space-y-6">
    <h2 class="text-xl font-semibold text-zinc-100">制作完成</h2>

    <div class="bg-zinc-900 border border-emerald-500/20 rounded-lg p-6 text-center">
      <div class="text-5xl mb-4">🎉</div>
      <h3 class="text-lg font-medium text-zinc-100">广告素材制作成功!</h3>
      <p class="text-zinc-500 text-sm mt-1">
        {{ store.currentTask.progress_message || '全流程已完成，可下载合成视频。' }}
      </p>

      <div class="mt-6 flex flex-col items-center gap-3">
        <a
          v-if="store.currentTask.output_path"
          :href="`/api/pipeline/${taskId}/download`"
          download
          class="inline-flex items-center gap-2 px-6 py-3 bg-emerald-500 text-zinc-950 font-semibold rounded-lg hover:bg-emerald-400 transition-colors active:scale-[0.98]"
        >
          <PhDownload :size="18" />
          下载合成视频
        </a>
        <p v-else class="text-sm text-zinc-500">
          素材已生成，可在素材库中查看。配置模板后可进行合成。
        </p>
      </div>
    </div>

    <button
      @click="$emit('restart')"
      class="w-full py-3 bg-zinc-800 text-zinc-300 rounded-lg hover:bg-zinc-700 transition-colors flex items-center justify-center gap-2"
    >
      <PhArrowLeft :size="16" />
      开始新的制作
    </button>
  </div>
</template>
