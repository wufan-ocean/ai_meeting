import api from './api'

export async function createTranscription(data) {
  console.log('[createTranscription] 开始调用，data:', data)
  console.log('[createTranscription] API baseURL:', api.defaults.baseURL)
  try {
    const result = await api.post('/transcriptions', data)
    console.log('[createTranscription] 请求成功:', result)
    return result
  } catch (error) {
    console.error('[createTranscription] 请求失败:', error)
    console.error('[createTranscription] 错误响应:', error.response)
    throw error
  }
}

export async function getTranscription(transcriptionId) {
  return await api.get(`/transcriptions/${transcriptionId}`)
}

export async function getTranscriptions(params = {}) {
  const query = new URLSearchParams(params).toString()
  return await api.get(`/transcriptions?${query}`)
}

export async function updateTranscriptionSegment(transcriptionId, segmentId, data) {
  return await api.patch(`/transcriptions/${transcriptionId}/segments/${segmentId}`, data)
}

export async function deleteTranscription(transcriptionId) {
  return await api.delete(`/transcriptions/${transcriptionId}`)
}

export async function syncTranscription(transcriptionId) {
  return await api.post(`/transcriptions/${transcriptionId}/sync`)
}
