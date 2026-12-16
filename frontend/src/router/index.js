import { createRouter, createWebHistory } from 'vue-router'
import HomePage from '../pages/Home.vue'

const routes = [
  { path: '/', name: 'home', component: HomePage },
  { path: '/blog/', alias: '/blog', name: 'blog', component: () => import('../pages/Blog.vue') },
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
