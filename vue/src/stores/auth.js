import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/services/api'
import { clearDangzeToken } from '@/services/dangze'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('meeting_token') || '')
  const user = ref(null)

  const isLoggedIn = computed(() => !!token.value)

  async function login(username, password) {
    try {
      const response = await api.post('/auth/login', { username, password })
      if (response.code === 200) {
        token.value = response.data.access_token
        user.value = response.data.user
        localStorage.setItem('meeting_token', token.value)
        localStorage.setItem('meeting_user', JSON.stringify(user.value))
        return true
      }
      return false
    } catch (error) {
      console.error('Login failed:', error)
      return false
    }
  }

  async function logout() {
    try {
      await api.post('/auth/logout')
    } catch (error) {
      console.error('Logout failed:', error)
    } finally {
      token.value = ''
      user.value = null
      localStorage.removeItem('meeting_token')
      localStorage.removeItem('meeting_user')
      clearDangzeToken()
    }
  }

  async function refreshToken() {
    try {
      const response = await api.post('/auth/refresh', { access_token: token.value })
      if (response.code === 200) {
        token.value = response.data.access_token
        localStorage.setItem('meeting_token', token.value)
        return true
      }
      return false
    } catch (error) {
      console.error('Token refresh failed:', error)
      return false
    }
  }

  function loadUserFromStorage() {
    const storedUser = localStorage.getItem('meeting_user')
    if (storedUser) {
      user.value = JSON.parse(storedUser)
    }
  }

  async function validateToken(tokenToValidate) {
    const controller = new AbortController()
    const timeoutId = setTimeout(() => controller.abort(), 10000) // 10秒超时
    
    try {
      const response = await api.get('/users/me', {
        headers: {
          'Authorization': `Bearer ${tokenToValidate}`
        },
        signal: controller.signal
      })
      clearTimeout(timeoutId)
      
      if (response.code === 200) {
        token.value = tokenToValidate
        user.value = response.data
        localStorage.setItem('meeting_token', tokenToValidate)
        localStorage.setItem('meeting_user', JSON.stringify(response.data))
        return true
      }
      return false
    } catch (error) {
      clearTimeout(timeoutId)
      console.error('Token validation failed:', error)
      if (error.name === 'AbortError') {
        console.error('Token validation timeout')
      }
      if (error.response?.status === 401 || error.response?.status === 403) {
        return false
      }
      return false
    }
  }

  return {
    token,
    user,
    isLoggedIn,
    login,
    logout,
    refreshToken,
    loadUserFromStorage,
    validateToken
  }
})
