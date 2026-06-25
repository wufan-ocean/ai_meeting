import api from './api'

export async function getJob(jobId) {
  return await api.get(`/jobs/${jobId}`)
}

export async function getJobs(params = {}) {
  const query = new URLSearchParams(params).toString()
  return await api.get(`/jobs?${query}`)
}
