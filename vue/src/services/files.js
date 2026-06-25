import api from './api'

const BACKEND_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'

export function uploadAudioFile(formData, onUploadProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    
    xhr.upload.addEventListener('progress', (event) => {
      if (event.lengthComputable && onUploadProgress) {
        onUploadProgress({
          loaded: event.loaded,
          total: event.total
        })
      }
    })
    
    xhr.addEventListener('load', () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          const response = JSON.parse(xhr.responseText)
          resolve({ data: response })
        } catch (e) {
          resolve({ data: xhr.responseText })
        }
      } else {
        try {
          const error = JSON.parse(xhr.responseText)
          reject({
            response: {
              data: error,
              status: xhr.status,
              statusText: xhr.statusText
            },
            message: `Request failed with status code ${xhr.status}`
          })
        } catch (e) {
          reject({
            response: {
              data: { detail: xhr.responseText },
              status: xhr.status,
              statusText: xhr.statusText
            },
            message: `Request failed with status code ${xhr.status}`
          })
        }
      }
    })
    
    xhr.addEventListener('error', () => {
      reject({
        message: 'Network Error'
      })
    })
    
    xhr.addEventListener('timeout', () => {
      reject({
        message: 'Request timeout'
      })
    })
    
    xhr.addEventListener('abort', () => {
      reject({
        message: 'Request aborted'
      })
    })
    
    const token = localStorage.getItem('meeting_token')
    
    xhr.open('POST', `${BACKEND_URL}/files/audio`)
    xhr.timeout = 600000
    
    if (token) {
      xhr.setRequestHeader('Authorization', `Bearer ${token}`)
    }
    
    xhr.send(formData)
  })
}

export async function getAudioFiles(params = {}) {
  const query = new URLSearchParams(params).toString()
  return await api.get(`/files/audio?${query}`)
}

export async function getAudioFile(fileId) {
  return await api.get(`/files/audio/${fileId}`)
}

export async function deleteAudioFile(fileId) {
  return await api.delete(`/files/audio/${fileId}`)
}
