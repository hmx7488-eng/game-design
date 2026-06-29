import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { TaskItem } from '@/types'

export const useTaskStore = defineStore('tasks', () => {
  const tasks = ref<TaskItem[]>([])
  const loading = ref(false)

  async function fetchTasks() {
    loading.value = true
    try {
      const res = await fetch('/api/tasks?limit=50')
      const data = await res.json()
      tasks.value = data.items || []
    } finally {
      loading.value = false
    }
  }

  return { tasks, loading, fetchTasks }
})
