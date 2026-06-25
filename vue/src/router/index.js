import { createRouter, createWebHashHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHashHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('@/views/Login.vue')
    },
    {
      path: '/',
      name: 'Layout',
      component: () => import('@/components/Layout/MainLayout.vue'),
      meta: { requiresAuth: true },
      children: [
        { path: '', name: 'Dashboard', component: () => import('@/views/Dashboard.vue') },
        { path: 'voiceprints', name: 'Voiceprints', component: () => import('@/views/Voiceprints.vue') },
        { path: 'transcriptions', name: 'Transcriptions', component: () => import('@/views/Transcriptions.vue') },
        { path: 'minutes', name: 'Minutes', component: () => import('@/views/Minutes.vue') },
        { path: 'tasks', name: 'Tasks', component: () => import('@/views/Tasks.vue') },
        { path: 'dangze', name: 'Dangze', component: () => import('@/views/Dangze.vue') },
        { path: 'profile', name: 'Profile', component: () => import('@/views/Profile.vue') },

        { path: 'debug-auth', name: 'DebugAuth', component: () => import('@/views/DebugAuth.vue') }
      ]
    }
  ]
})

router.beforeEach(async (to, from, next) => {
  const authStore = useAuthStore()
  
  // 如果已经跳转到登录页，直接放行，避免循环
  if (to.path === '/login') {
    next()
    return
  }
  
  if (to.meta.requiresAuth) {
    let tokenToValidate = null
    
    // 1. 优先使用URL中的token
    const urlParams = new URLSearchParams(window.location.hash.split('?')[1] || '')
    const tokenParam = urlParams.get('token')
    if (tokenParam) {
      tokenToValidate = tokenParam
      localStorage.setItem('meeting_token', tokenParam)
    }
    
    // 2. 如果URL没有token，使用localStorage中的token
    if (!tokenToValidate) {
      tokenToValidate = localStorage.getItem('meeting_token')
    }
    
    // 3. 验证token
    if (tokenToValidate) {
      console.log('[Router] Validating token...')
      const isValid = await authStore.validateToken(tokenToValidate)
      console.log('[Router] Token valid:', isValid)
      
      if (isValid) {
        next()
        return
      } else {
        console.log('[Router] Token invalid, redirecting to login')
        localStorage.removeItem('meeting_token')
        localStorage.removeItem('meeting_user')
        authStore.token = ''
        authStore.user = null
        next('/login')
        return
      }
    }
    
    // 4. 没有token，跳转到登录
    console.log('[Router] No token found, redirecting to login')
    next('/login')
  } else {
    next()
  }
})

export default router
