import { createRouter, createWebHistory } from 'vue-router'
import HomePage from '../pages/Home.vue'

const BoardPage = () => import('../pages/posts/BoardPage.vue')
const TOPIC = ':topic(monologue|diary|society)'

const routes = [
  { path: '/', name: 'home', component: HomePage },
  {
    path: '/posts',
    component: BoardPage,
    children: [
      { path: '', name: 'board', component: { render: () => null } },
      { path: TOPIC, name: 'topic', component: () => import('../pages/posts/PostList.vue') },
      { path: `${TOPIC}/:id(\\d+)`, name: 'post', component: () => import('../pages/posts/PostView.vue') },
    ],
  },
  // 예전 주소
  { path: '/blog/:rest(.*)*', redirect: '/posts' },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
