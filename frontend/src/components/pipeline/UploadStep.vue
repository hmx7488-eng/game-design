<script setup lang="ts">
import { ref } from 'vue'
import { PhUpload, PhVideo } from '@phosphor-icons/vue'

const props = defineProps<{ files: { game: File | null; ref: File | null } }>()
const emit = defineEmits<{ next: [] }>()

const error = ref('')

function onDragOver(e: DragEvent) { e.preventDefault() }
function onDrop(e: DragEvent, target: 'game' | 'ref') {
  e.preventDefault()
  const file = e.dataTransfer?.files?.[0]
  if (file) {
    if (target === 'game') props.files.game = file
    else props.files.ref = file
  }
}

function canProceed(): boolean {
  return !!(props.files.game && props.files.ref)
}

function proceed() {
  if (!canProceed()) {
    error.value = '请上传游戏视频和参考视频'
    return
  }
  error.value = ''
  emit('next')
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
        class="border-2 border-dashed rounded-lg p-8 text-center transition-colors relative"
        :class="files.game ? 'border-emerald-500/30 bg-emerald-500/5' : 'border-zinc-700 hover:border-zinc-500 bg-zinc-900'"
      >
        <PhVideo v-if="!files.game" :size="32" class="text-zinc-500 mx-auto mb-3" />
        <PhUpload v-else :size="32" class="text-emerald-400 mx-auto mb-3" />
        <p class="text-sm text-zinc-300 font-medium">游戏视频</p>
        <p class="text-xs text-zinc-500 mt-1">{{ files.game ? files.game.name : '拖拽或点击上传' }}</p>
        <input
          type="file"
          accept="video/*"
          class="absolute inset-0 opacity-0 cursor-pointer"
          @change="e => files.game = (e.target as HTMLInputElement).files?.[0] || null"
        />
      </div>

      <!-- Reference video -->
      <div
        @dragover="onDragOver"
        @drop="e => onDrop(e, 'ref')"
        class="border-2 border-dashed rounded-lg p-8 text-center transition-colors relative"
        :class="files.ref ? 'border-emerald-500/30 bg-emerald-500/5' : 'border-zinc-700 hover:border-zinc-500 bg-zinc-900'"
      >
        <PhVideo v-if="!files.ref" :size="32" class="text-zinc-500 mx-auto mb-3" />
        <PhUpload v-else :size="32" class="text-emerald-400 mx-auto mb-3" />
        <p class="text-sm text-zinc-300 font-medium">参考视频</p>
        <p class="text-xs text-zinc-500 mt-1">{{ files.ref ? files.ref.name : '拖拽或点击上传' }}</p>
        <input
          type="file"
          accept="video/*"
          class="absolute inset-0 opacity-0 cursor-pointer"
          @change="e => files.ref = (e.target as HTMLInputElement).files?.[0] || null"
        />
      </div>
    </div>

    <p v-if="error" class="text-sm text-rose-400">{{ error }}</p>

    <button
      @click="proceed"
      :disabled="!canProceed()"
      class="w-full py-3 bg-emerald-500 text-zinc-950 font-semibold rounded-lg hover:bg-emerald-400 disabled:opacity-40 disabled:cursor-not-allowed transition-colors active:scale-[0.98]"
    >
      下一步：配置参数
    </button>
  </div>
</template>
