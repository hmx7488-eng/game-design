<script setup lang="ts">
import { useRoute } from 'vue-router'
import PipelineWizard from '@/components/pipeline/PipelineWizard.vue'

const route = useRoute()
const taskId = (route.params.taskId as string) || ''
</script>

<template>
  <PipelineWizard :initial-task-id="taskId" />
</template>
