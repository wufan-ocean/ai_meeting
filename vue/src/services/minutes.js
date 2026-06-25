import api from './api'

export async function generateMinutes(data) {
  return await api.post('/minutes', data, {
    timeout: 600000
  })
}

export async function getMinutes(minutesId) {
  return await api.get(`/minutes/${minutesId}`)
}

export async function getMinutesList(params = {}) {
  const query = new URLSearchParams(params).toString()
  return await api.get(`/minutes?${query}`)
}

export async function updateMinutesSection(minutesId, sectionId, data) {
  return await api.patch(`/minutes/${minutesId}/sections/${sectionId}`, data)
}

export async function batchUpdateMinutesSections(minutesId, data) {
  return await api.put(`/minutes/${minutesId}/sections`, data)
}

export async function deleteMinutes(minutesId) {
  return await api.delete(`/minutes/${minutesId}`)
}
