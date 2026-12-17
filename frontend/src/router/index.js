import { createRouter, createWebHistory } from 'vue-router'
import HomePage from '../pages/Home.vue'

const BoardPage = () => import('../pages/posts/BoardPage.vue')

const routes = [
  { path: '/', name: 'home', component: HomePage },
  {
    path: '/posts',
    component: BoardPage,
    children: [
      { path: '', name: 'board', component: { render: () => null } },
      { path: 'write', name: 'write', component: () => import('../pages/posts/WriteView.vue') },
      { path: ':topic', name: 'topic', component: () => import('../pages/posts/PostList.vue') },
      { path: ':topic/:id(\\d+)', name: 'post', component: () => import('../pages/posts/PostView.vue') },
      { path: ':topic/:id(\\d+)/edit', name: 'edit', component: () => import('../pages/posts/WriteView.vue') },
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
