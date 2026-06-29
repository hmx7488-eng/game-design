<script setup lang="ts">
import { ref } from 'vue'
import type { SlotConfig, TemplateData } from '@/types'
import CanvasPreview from './CanvasPreview.vue'
import Timeline from './Timeline.vue'
import SlotEditor from './SlotEditor.vue'
import { useTemplateStore } from '@/stores/templates'
import { useRoute } from 'vue-router'
import { PhFloppyDisk } from '@phosphor-icons/vue'
import { onMounted } from 'vue'

const route = useRoute()
const store = useTemplateStore()

const template = ref<TemplateData>({
  name: '新建模板',
  json_content: {
    duration: 16.5,
    fps: 30,
    canvas: { width: 720, height: 1280 },
    game_window: { x: 36, y: 197, width: 684, height: 660 },
    feather: 5,
    slots: [
      { name: 'Slot 1', material_type: 'sticker', category_filter: '', blend_mode: 'screen', region: 'top-bar', start_time: 0.2, duration: 6, scale: 0.22, alpha: 0.75 },
      { name: 'Slot 2', material_type: 'text_animation', category_filter: '', blend_mode: 'normal', region: 'window-top-left', start_time: 0.8, duration: 4, scale: 0.35, alpha: 0.95 },
      { name: 'Slot 3', material_type: 'effect', category_filter: '', blend_mode: 'screen', region: 'window-top-right', start_time: 5.5, duration: 4.5, scale: 0.25, alpha: 0.8 },
      { name: 'Slot 4', material_type: 'text_animation', category_filter: '', blend_mode: 'normal', region: 'window-bottom-left', start_time: 10.5, duration: 4.5, scale: 0.3, alpha: 0.92 },
      { name: 'Slot 5', material_type: 'overlay', category_filter: '', blend_mode: 'screen', region: 'window-center', start_time: 12, duration: 3.5, scale: 0.7, alpha: 0.45 },
    ],
  },
})

const selectedSlotIndex = ref(0)
const saving = ref(false)

const templateId = route.params.templateId as string | undefined

onMounted(async () => {
  if (templateId) {
    await store.loadTemplate(Number(templateId))
    if (store.currentTemplate) {
      template.value = store.currentTemplate
    }
  }
})

function updateSlot(index: number, field: string, value: any) {
  const slot = template.value.json_content.slots[index]
  if (slot) (slot as any)[field] = value
}

async function save() {
  saving.value = true
  try {
    if (templateId) {
      template.value.id = Number(templateId)
    }
    await store.saveTemplate(template.value)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="flex gap-4 h-[calc(100vh-6rem)]">
    <!-- Left: Canvas -->
    <div class="flex-1 flex flex-col gap-4 min-w-0">
      <div class="flex items-center justify-between shrink-0">
        <input
          v-model="template.name"
          class="bg-transparent text-xl font-semibold text-zinc-100 border-b border-transparent hover:border-zinc-700 focus:border-emerald-500/50 focus:outline-none px-1 py-0.5"
        />
        <button
          @click="save"
          :disabled="saving"
          class="flex items-center gap-2 px-4 py-2 bg-emerald-500 text-zinc-950 text-sm font-semibold rounded-lg hover:bg-emerald-400 disabled:opacity-40 transition-colors active:scale-[0.98]"
        >
          <PhFloppyDisk :size="16" />
          {{ saving ? '保存中...' : '保存' }}
        </button>
      </div>

      <CanvasPreview
        :template="template.json_content"
        :selected-slot-index="selectedSlotIndex"
        @select-slot="selectedSlotIndex = $event"
        @update-slot-position="(idx, x, y) => { updateSlot(idx, 'offset_x', x); updateSlot(idx, 'offset_y', y) }"
      />

      <Timeline
        :slots="template.json_content.slots"
        :duration="template.json_content.duration"
        :selected-index="selectedSlotIndex"
        @select="selectedSlotIndex = $event"
        @update="(idx, field, val) => updateSlot(idx, field, val)"
      />
    </div>

    <!-- Right: Parameters -->
    <div class="w-72 shrink-0">
      <SlotEditor
        v-if="template.json_content.slots[selectedSlotIndex]"
        :slot="template.json_content.slots[selectedSlotIndex]"
        :index="selectedSlotIndex"
        @update="(f, v) => updateSlot(selectedSlotIndex, f, v)"
      />
    </div>
  </div>
</template>
