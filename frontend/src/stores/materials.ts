import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { MaterialItem } from '@/types'

export const useMaterialsStore = defineStore('materials', () => {
  const items = ref<MaterialItem[]>([])
  const loading = ref(false)
  const error = ref('')
  const typeFilter = ref('')
  const categoryFilter = ref('')

  async function fetchMaterials(type?: string, category?: string) {
    loading.value = true
    error.value = ''
    try {
      const params = new URLSearchParams()
      if (type) params.set('type', type)
      if (category) params.set('category', category)
      const res = await fetch(`/api/materials?${params}`)
      const data = await res.json()
      items.value = data.items || []
    } catch (e: any) {
      error.value = e.message || '加载失败'
    } finally {
      loading.value = false
    }
  }

  async function deleteMaterial(id: number) {
    await fetch(`/api/materials/${id}`, { method: 'DELETE' })
    items.value = items.value.filter(it => it.id !== id)
  }

  return { items, loading, error, typeFilter, categoryFilter, fetchMaterials, deleteMaterial }
})
