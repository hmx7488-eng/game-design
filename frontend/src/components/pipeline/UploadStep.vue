<script setup lang="ts">
import { ref } from 'vue'
import { PhUpload, PhVideo } from '@phosphor-icons/vue'

const emit = defineEmits<{ next: [] }>()

const gameVideo = ref<File | null>(null)
const refVideo = ref<File | null>(null)
const uploading = ref(false)
const error = ref('')

async function onSubmit() {
  if (!gameVideo.value || !refVideo.value) {
    error.value = '请上传游戏视频和参考视频'
    return
  }
  uploading.value = true
  error.value = ''
  try {
    const form = new FormData()
    form.append('game_video', gameVideo.value)
    form.append('ref_video', refVideo.value)
    form.append('config', JSON.stringify({}))

    const res = await fetch('/api/pipeline', { method: 'POST', body: form })
    if (!res.ok) throw new Error('启动失败')
    emit('next')
  } catch (e: any) {
    error.value = e.message || '上传失败'
  } finally {
    uploading.value = false
  }
}

function onDragOver(e: DragEvent) { e.preventDefault() }
function onDrop(e: DragEvent, target: 'game' | 'ref') {
  e.preventDefault()
  const file = e.dataTransfer?.files?.[0]
  if (file) {
    if (target === 'game') gameVideo.value = file
    else refVideo.value = file
  }
}
</script>

<template>
  <div class="space-y-6">
    <h2 class="text-xl font-semibold text-zinc-100">上传视频</h2>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
      <!-- Game video -->
      <div
        @dragover="onDragOver"
        @drop="e => onDrop(e, 'game')"
        class="border-2 border-dashed rounded-lg p-8 text-center transition-colors"
        :class="gameVideo ? 'border-emerald-500/30 bg-emerald-500/5' : 'border-zinc-700 hover:border-zinc-500 bg-zinc-900'"
      >
        <PhVideo v-if="!gameVideo" :size="32" class="text-zinc-500 mx-auto mb-3" />
        <PhUpload v-else :size="32" class="text-emerald-400 mx-auto mb-3" />
        <p class="text-sm text-zinc-300 font-medium">游戏视频</p>
        <p class="text-xs text-zinc-500 mt-1">{{ gameVideo ? gameVideo.name : '拖拽或点击上传' }}</p>
        <input
          type="file"
          accept="video/*"
          class="absolute inset-0 opacity-0 cursor-pointer"
          @change="e => gameVideo = (e.target as HTMLInputElement).files?.[0] || null"
        />
      </div>

      <!-- Reference video -->
      <div
        @dragover="onDragOver"
        @drop="e => onDrop(e, 'ref')"
        class="border-2 border-dashed rounded-lg p-8 text-center transition-colors relative"
        :class="refVideo ? 'border-emerald-500/30 bg-emerald-500/5' : 'border-zinc-700 hover:border-zinc-500 bg-zinc-900'"
      >
        <PhVideo v-if="!refVideo" :size="32" class="text-zinc-500 mx-auto mb-3" />
        <PhUpload v-else :size="32" class="text-emerald-400 mx-auto mb-3" />
        <p class="text-sm text-zinc-300 font-medium">参考视频</p>
        <p class="text-xs text-zinc-500 mt-1">{{ refVideo ? refVideo.name : '拖拽或点击上传' }}</p>
        <input
          type="file"
          accept="video/*"
          class="absolute inset-0 opacity-0 cursor-pointer"
          @change="e => refVideo = (e.target as HTMLInputElement).files?.[0] || null"
        />
      </div>
    </div>

    <p v-if="error" class="text-sm text-rose-400">{{ error }}</p>

    <button
      @click="onSubmit"
      :disabled="!gameVideo || !refVideo || uploading"
      class="w-full py-3 bg-emerald-500 text-zinc-950 font-semibold rounded-lg hover:bg-emerald-400 disabled:opacity-40 disabled:cursor-not-allowed transition-colors active:scale-[0.98]"
    >
      {{ uploading ? '上传中...' : '开始制作' }}
    </button>
  </div>
</template>
