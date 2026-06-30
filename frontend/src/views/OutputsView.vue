<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { PhPlay, PhDownload, PhTrash, PhFilmSlate } from '@phosphor-icons/vue'
import LoadingSkeleton from '@/components/common/LoadingSkeleton.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import ErrorState from '@/components/common/ErrorState.vue'

interface OutputItem {
  id: number
  name: string
  size_mb: number
  version: string
  created_at: string
  url: string
  download_url: string
}

const videos = ref<OutputItem[]>([])
const loading = ref(true)
const error = ref('')
const playingId = ref<number | null>(null)

async function fetchOutputs() {
  loading.value = true
  error.value = ''
  try {
    const res = await fetch('/api/outputs')
    const data = await res.json()
    videos.value = data.items || []
  } catch (e: any) {
    error.value = e.message || '加载失败'
  } finally {
    loading.value = false
  }
}

async function deleteVideo(id: number) {
  await fetch(`/api/outputs/${id}`, { method: 'DELETE' })
  if (playingId.value === id) playingId.value = null
  await fetchOutputs()
}

onMounted(fetchOutputs)
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-2xl font-semibold text-zinc-100">合成视频</h1>
        <p class="text-zinc-400 text-sm mt-1">{{ videos.length }} 个产出，来自多个版本</p>
      </div>
      <router-link
        to="/pipeline"
        class="px-4 py-2 bg-emerald-500 text-zinc-950 text-sm font-semibold rounded-lg hover:bg-emerald-400 transition-colors active:scale-[0.98]"
      >
        新建制作
      </router-link>
    </div>

    <LoadingSkeleton v-if="loading" />

    <ErrorState v-else-if="error" :message="error" @retry="fetchOutputs" />

    <EmptyState
      v-else-if="videos.length === 0"
      title="暂无合成视频"
      description="完成制作流程后，合成视频将出现在这里。"
      action="前往制作流程"
      @action-click="$router.push('/pipeline')"
    />

    <!-- Player -->
    <div v-if="playingId !== null" class="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
      <div class="flex items-center justify-between px-4 py-2 border-b border-zinc-800">
        <span class="text-sm text-zinc-300 font-medium">
          {{ videos.find(v => v.id === playingId)?.name }}
        </span>
        <button @click="playingId = null" class="text-xs text-zinc-500 hover:text-zinc-300">关闭</button>
      </div>
      <video
        :src="videos.find(v => v.id === playingId)?.url"
        controls
        autoplay
        class="w-full max-h-[60vh] bg-black"
      />
    </div>

    <!-- Grid -->
    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
      <div
        v-for="video in videos"
        :key="video.id"
        class="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden group hover:border-emerald-500/20 transition-all"
      >
        <!-- Thumbnail placeholder + play button -->
        <div
          class="relative aspect-video bg-zinc-950 flex items-center justify-center cursor-pointer"
          @click="playingId = video.id"
        >
          <div class="flex flex-col items-center gap-2 text-zinc-500 group-hover:text-emerald-400 transition-colors">
            <PhPlay :size="36" weight="fill" />
            <span class="text-xs">{{ video.size_mb }} MB</span>
          </div>
        </div>

        <div class="p-3 border-t border-zinc-800">
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0 flex-1">
              <p class="text-sm text-zinc-200 font-medium truncate" :title="video.name">
                {{ video.name }}
              </p>
              <p class="text-xs text-zinc-500 mt-0.5">
                {{ video.version }} &middot; {{ video.created_at }}
              </p>
            </div>
            <div class="flex items-center gap-1 shrink-0">
              <a
                :href="video.download_url"
                download
                class="p-1.5 text-zinc-500 hover:text-emerald-400 transition-colors rounded"
                title="下载"
              >
                <PhDownload :size="16" />
              </a>
              <button
                @click="deleteVideo(video.id)"
                class="p-1.5 text-zinc-600 hover:text-rose-400 transition-colors rounded opacity-0 group-hover:opacity-100"
                title="删除"
              >
                <PhTrash :size="14" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
