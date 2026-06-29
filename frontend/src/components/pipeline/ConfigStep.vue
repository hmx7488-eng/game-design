<script setup lang="ts">
import { ref } from 'vue'
import { PhArrowLeft, PhRocket } from '@phosphor-icons/vue'

const props = defineProps<{ config: { animate: boolean } }>()
const emit = defineEmits<{ back: []; submit: [taskId: string] }>()

const model = ref('qwen-vl-max')
const imageModel = ref('qwen-image-2.0-pro')
const imageSize = ref('1024*1024')
const animate = ref(false)
const submitting = ref(false)

async function onSubmit() {
  submitting.value = true
  try {
    // Submit pipeline with config
    // (Upload is done in UploadStep, here we just transition)
    // Actually config is passed to the upload step's form already
    emit('submit', 'pending')
  } catch {
    submitting.value = false
  }
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center gap-3">
      <button @click="$emit('back')" class="p-1.5 text-zinc-400 hover:text-zinc-200 rounded-lg hover:bg-zinc-800">
        <PhArrowLeft :size="20" />
      </button>
      <h2 class="text-xl font-semibold text-zinc-100">配置参数</h2>
    </div>

    <div class="bg-zinc-900 border border-zinc-800 rounded-lg p-5 space-y-4">
      <div>
        <label class="block text-sm font-medium text-zinc-300 mb-1">视觉模型</label>
        <select v-model="model" class="w-full bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-2 text-sm text-zinc-200 focus:outline-none focus:border-emerald-500/50">
          <option value="qwen-vl-max">qwen-vl-max</option>
          <option value="qwen-vl-plus">qwen-vl-plus</option>
        </select>
      </div>

      <div>
        <label class="block text-sm font-medium text-zinc-300 mb-1">图像生成模型</label>
        <select v-model="imageModel" class="w-full bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-2 text-sm text-zinc-200 focus:outline-none focus:border-emerald-500/50">
          <option value="qwen-image-2.0-pro">qwen-image-2.0-pro</option>
        </select>
      </div>

      <div>
        <label class="block text-sm font-medium text-zinc-300 mb-1">图像尺寸</label>
        <select v-model="imageSize" class="w-full bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-2 text-sm text-zinc-200 focus:outline-none focus:border-emerald-500/50">
          <option value="1024*1024">1024x1024</option>
          <option value="720*1280">720x1280 (竖屏)</option>
          <option value="1280*720">1280x720 (横屏)</option>
        </select>
      </div>

      <label class="flex items-center gap-3 cursor-pointer">
        <input v-model="animate" type="checkbox" class="w-4 h-4 rounded accent-emerald-500" />
        <span class="text-sm text-zinc-300">生成后自动动画化素材</span>
      </label>
    </div>

    <button
      @click="onSubmit"
      :disabled="submitting"
      class="w-full py-3 bg-emerald-500 text-zinc-950 font-semibold rounded-lg hover:bg-emerald-400 disabled:opacity-40 transition-colors flex items-center justify-center gap-2 active:scale-[0.98]"
    >
      <PhRocket :size="18" />
      {{ submitting ? '提交中...' : '启动全流程制作' }}
    </button>
  </div>
</template>
