import axios from 'axios'

const DANGZE_BASE_URL = import.meta.env.VITE_DANGZE_BASE_URL || 'https://your-dangze-server.com'

let dangzeToken = localStorage.getItem('dangze_token') || ''

const dangzeApi = axios.create({
  baseURL: `${DANGZE_BASE_URL}/jeecg-boot`,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

dangzeApi.interceptors.request.use((config) => {
  if (dangzeToken) {
    config.headers['X-Access-Token'] = dangzeToken
  }
  console.log('[Dangze API] Request:', config.method?.toUpperCase(), config.url)
  console.log('[Dangze API] Headers:', config.headers)
  console.log('[Dangze API] Token:', dangzeToken ? '已设置' : '未设置')
  return config
})

dangzeApi.interceptors.response.use(
  (response) => {
    console.log('[Dangze API] Response:', response.status, response.statusText)
    console.log('[Dangze API] Response Data:', response.data)
    return response.data
  },
  (error) => {
    console.error('[Dangze API] Error:', error.message)
    console.error('[Dangze API] Error Response:', error.response?.data)
    console.error('[Dangze API] Error Status:', error.response?.status)
    
    const errorMessage = error.response?.data?.message || ''
    if (error.response?.status === 401 || errorMessage.includes('Token失效') || errorMessage.includes('重新登录')) {
      console.error('当责系统登录失败或token过期')
      dangzeToken = ''
      localStorage.removeItem('dangze_token')
    }
    return Promise.reject(error)
  }
)

export function setDangzeToken(token) {
  dangzeToken = token
  localStorage.setItem('dangze_token', token)
}

export function getDangzeToken() {
  return dangzeToken
}

export function clearDangzeToken() {
  dangzeToken = ''
  localStorage.removeItem('dangze_token')
}

export async function getCaptcha(key) {
  const response = await dangzeApi.get(`/sys/randomImage/${key}`)
  return response
}

export async function loginDangze(username, password, captcha, checkKey) {
  const res = await dangzeApi.post('/sys/login', {
    username,
    password,
    captcha,
    checkKey
  })
  if (res.success && res.result?.token) {
    setDangzeToken(res.result.token)
  }
  return res
}

export async function getDangzeUsers(params = {}) {
  return await dangzeApi.get('/sys/user/list', { params })
}

export async function getDangzeDepartments() {
  return await dangzeApi.get('/sys/sysDepart/queryTreeList1')
}

export async function saveDangzeDraft(taskData) {
  return await dangzeApi.post('/dz/tasks/saveDraft', taskData)
}

export async function publishDangzeTask(taskData) {
  return await dangzeApi.post('/dz/tasks/add', taskData)
}

export async function getTaskTags(taskId) {
  return await dangzeApi.get('/dz/taskTags/list', { params: { taskId } })
}

export async function getDangzeTasks(params = {}) {
  return await dangzeApi.get('/dz/tasks/list', { params })
}

export async function getDangzeTaskById(id) {
  return await dangzeApi.get(`/dz/tasks/${id}`)
}

export async function updateDangzeTask(taskData) {
  return await dangzeApi.put('/dz/tasks/edit', taskData)
}

export async function deleteDangzeTask(id) {
  return await dangzeApi.delete(`/dz/tasks/${id}`)
}

export default dangzeApi
