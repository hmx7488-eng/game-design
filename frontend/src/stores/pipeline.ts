import { defineStore } from 'pinia'
import { ref, reactive } from 'vue'
import type { TaskItem, WsEvent } from '@/types'

export const usePipelineStore = defineStore('pipeline', () => {
  const currentTask = reactive<TaskItem>({
    task_id: '',
    status: 'pending',
    phase: null,
    progress: 0,
    progress_message: null,
    output_path: null,
    error_message: null,
  })

  const wsConnected = ref(false)

  let ws: WebSocket | null = null
  let pollTimer: ReturnType<typeof setInterval> | null = null

  function connectWebSocket(taskId: string, onEvent?: (e: WsEvent) => void) {
    if (ws) ws.close()
    if (pollTimer) clearInterval(pollTimer)

    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    const url = `${protocol}//${location.host}/ws/task/${taskId}`
    ws = new WebSocket(url)

    ws.onopen = () => { wsConnected.value = true }
    ws.onmessage = (event) => {
      try {
        const data: WsEvent = JSON.parse(event.data)
        if (data.event === 'phase' && data.phase) currentTask.phase = data.phase
        if (data.progress !== undefined) currentTask.progress = data.progress
        if (data.message) currentTask.progress_message = data.message
        if (data.output_path) currentTask.output_path = data.output_path
        if (data.event === 'complete') currentTask.status = 'completed'
        if (data.event === 'cancelled') {
          currentTask.status = 'cancelled'
          currentTask.progress_message = data.message || '任务已取消'
        }
        if (data.event === 'error') {
          currentTask.status = 'failed'
          currentTask.error_message = data.message || null
        }
        onEvent?.(data)
      } catch (err) {
        console.error('[PipelineStore] WebSocket message parse error:', err)
      }
    }
    ws.onclose = () => {
      wsConnected.value = false
      pollTimer = setInterval(async () => {
        try {
          const res = await fetch(`/api/tasks/${taskId}`)
          if (!res.ok) return
          const t = await res.json()
          if (t.status) {
            currentTask.status = t.status
            currentTask.phase = t.phase
            currentTask.progress = t.progress
            currentTask.progress_message = t.progress_message
            currentTask.output_path = t.output_path
            if (t.status === 'completed' || t.status === 'failed' || t.status === 'cancelled') {
              if (pollTimer) clearInterval(pollTimer)
            }
          }
        } catch (err) {
          console.error('[PipelineStore] Poll fetch error:', err)
        }
      }, 3000)
    }
  }

  async function cancelTask(taskId: string) {
    try {
      const res = await fetch(`/api/pipeline/${taskId}`, { method: 'DELETE' })
      if (res.ok) {
        currentTask.status = 'cancelled'
        currentTask.progress_message = '任务已取消'
      }
    } catch (err) {
      console.error('[PipelineStore] Cancel error:', err)
    }
  }

  function disconnect() {
    if (ws) { ws.close(); ws = null }
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
  }

  return { currentTask, wsConnected, connectWebSocket, disconnect, cancelTask }
})
