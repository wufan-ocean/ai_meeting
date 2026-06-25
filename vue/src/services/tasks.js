import api from './api'

export async function generateTasks(minutesId, options = {}) {
  const data = {
    minutes_id: minutesId
  }
  
  if (options.llm_provider) {
    data.llm_provider = options.llm_provider
  }
  
  if (options.llm_model) {
    data.llm_model = options.llm_model
  }
  
  return await api.post('/tasks/generate', data, {
    timeout: 600000
  })
}

export async function getTasks(params = {}) {
  const query = new URLSearchParams(params).toString()
  return await api.get(`/tasks?${query}`)
}

export async function getTask(taskId) {
  return await api.get(`/tasks/${taskId}`)
}

export async function updateTask(taskId, data) {
  console.log('[API] PATCH /tasks/' + taskId, JSON.stringify(data, null, 2))
  try {
    const response = await api.patch(`/tasks/${taskId}`, data)
    console.log('[API] Response:', response)
    return response
  } catch (error) {
    console.error('[API] Error:', error.message)
    if (error.response?.data) {
      console.error('[API] Error Response:', JSON.stringify(error.response.data, null, 2))
      if (error.response.data.detail) {
        console.error('[API] Validation Errors:')
        error.response.data.detail.forEach((err, idx) => {
          console.error(`  [${idx + 1}] ${JSON.stringify(err)}`)
        })
      }
    }
    console.error('[API] Error Status:', error.response?.status)
    throw error
  }
}

export async function deleteTask(taskId) {
  return await api.delete(`/tasks/${taskId}`)
}

export async function exportTasks(params = {}) {
  const query = new URLSearchParams(params).toString()
  return await api.get(`/tasks/export?${query}`)
}
