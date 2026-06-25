import api from './api'

export async function registerVoiceprint(data) {
  return await api.post('/voiceprints', data)
}

export async function getVoiceprints(params = {}) {
  const query = new URLSearchParams(params).toString()
  return await api.get(`/voiceprints?${query}`)
}

export async function getVoiceprint(voiceprintId) {
  return await api.get(`/voiceprints/${voiceprintId}`)
}

export async function updateVoiceprint(voiceprintId, data) {
  return await api.patch(`/voiceprints/${voiceprintId}`, data)
}

export async function deleteVoiceprint(voiceprintId) {
  return await api.delete(`/voiceprints/${voiceprintId}`)
}
