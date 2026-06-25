import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 600000,
  headers: {
    'Content-Type': 'application/json'
  },
  maxRedirects: 0
})

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('meeting_token')
    if (token) {
      config.headers.set('Authorization', `Bearer ${token}`)
    }
    
    if (config.data instanceof FormData) {
      config.headers.set('Content-Type', 'multipart/form-data')
    }
    
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

api.interceptors.response.use(
  (response) => {
    return response.data
  },
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('meeting_token')
      localStorage.removeItem('meeting_user')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export default api