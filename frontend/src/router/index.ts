import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'dashboard', component: () => import('@/views/DashboardView.vue') },
    { path: '/pipeline', name: 'pipeline', component: () => import('@/views/PipelineView.vue') },
    { path: '/pipeline/:taskId', name: 'pipeline-task', component: () => import('@/views/PipelineView.vue') },
    { path: '/editor', name: 'editor', component: () => import('@/views/EditorView.vue') },
    { path: '/editor/:templateId', name: 'editor-edit', component: () => import('@/views/EditorView.vue') },
    { path: '/materials', name: 'materials', component: () => import('@/views/MaterialsView.vue') },
    { path: '/borders', name: 'borders', component: () => import('@/views/BordersView.vue') },
    { path: '/outputs', name: 'outputs', component: () => import('@/views/OutputsView.vue') },
    { path: '/history', name: 'history', component: () => import('@/views/HistoryView.vue') },
  ],
})

export default router
