import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { TemplateData } from '@/types'

export const useTemplateStore = defineStore('templates', () => {
  const templates = ref<TemplateData[]>([])
  const currentTemplate = ref<TemplateData | null>(null)
  const loading = ref(false)

  async function fetchTemplates() {
    loading.value = true
    try {
      const res = await fetch('/api/templates')
      const data = await res.json()
      templates.value = data.items || []
    } finally {
      loading.value = false
    }
  }

  async function loadTemplate(id: number) {
    loading.value = true
    try {
      const res = await fetch(`/api/templates/${id}`)
      currentTemplate.value = await res.json()
    } finally {
      loading.value = false
    }
  }

  async function saveTemplate(data: TemplateData) {
    if (data.id) {
      await fetch(`/api/templates/${data.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: data.name || 'Untitled',
          description: data.description,
          json_content: data.json_content,
          game_window: data.game_window,
        }),
      })
    } else {
      await fetch('/api/templates', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: data.name || 'Untitled',
          description: data.description,
          json_content: data.json_content,
          game_window: data.game_window,
        }),
      })
    }
  }

  return { templates, currentTemplate, loading, fetchTemplates, loadTemplate, saveTemplate }
})
