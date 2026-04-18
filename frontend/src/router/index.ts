import { createRouter, createWebHistory } from 'vue-router'
import DashboardView from '@/views/DashboardView.vue'
import GamesView from '@/views/GamesView.vue'
import OddsView from '@/views/OddsView.vue'
import MetricsView from '@/views/MetricsView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'dashboard',
      component: DashboardView
    },
    {
      path: '/games',
      name: 'games',
      component: GamesView
    },
    {
      path: '/odds',
      name: 'odds',
      component: OddsView
    },
    {
      path: '/metrics',
      name: 'metrics',
      component: MetricsView
    }
  ]
})

export default router