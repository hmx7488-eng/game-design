<script setup lang="ts">
import MaterialCard from './MaterialCard.vue'
import MaterialFilter from './MaterialFilter.vue'
import MaterialPreview from './MaterialPreview.vue'
import LoadingSkeleton from '@/components/common/LoadingSkeleton.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import ErrorState from '@/components/common/ErrorState.vue'
import { useMaterialsStore } from '@/stores/materials'
import type { MaterialItem } from '@/types'
import { onMounted, ref } from 'vue'

const store = useMaterialsStore()
const previewItem = ref<MaterialItem | null>(null)

onMounted(() => {
  store.fetchMaterials()
})

function onTypeChange(type: string) {
  store.typeFilter = type
  store.fetchMaterials(type, store.categoryFilter)
}

function onCategoryChange(category: string) {
  store.categoryFilter = category
  store.fetchMaterials(store.typeFilter, category)
}

async function onDelete() {
  if (previewItem.value) {
    await store.deleteMaterial(previewItem.value.id)
    previewItem.value = null
  }
}
</script>

<template>
  <div class="flex gap-6">
    <MaterialFilter
      :active-type="store.typeFilter"
      :active-category="store.categoryFilter"
      @select-type="onTypeChange"
      @select-category="onCategoryChange"
    />

    <div class="flex-1">
      <div class="flex items-center justify-between mb-4">
        <h2 class="text-lg font-semibold text-zinc-100">
          素材列表
          <span class="text-zinc-500 text-sm font-normal ml-2">({{ store.items.length }})</span>
        </h2>
      </div>

      <LoadingSkeleton v-if="store.loading" :lines="6" />

      <ErrorState
        v-else-if="store.error"
        :message="store.error"
        @retry="store.fetchMaterials(store.typeFilter, store.categoryFilter)"
      />

      <EmptyState
        v-else-if="store.items.length === 0"
        title="暂无素材"
        description="请先通过制作流程生成素材，或将素材文件放入 materials_output_v3 目录。"
        action="前往制作流程"
        @action-click="$router.push('/pipeline')"
      />

      <div v-else class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
        <MaterialCard
          v-for="item in store.items"
          :key="item.id"
          :material="item"
          @click="previewItem = item"
        />
      </div>
    </div>
  </div>

  <MaterialPreview
    :material="previewItem"
    @close="previewItem = null"
    @delete="onDelete"
  />
</template>
