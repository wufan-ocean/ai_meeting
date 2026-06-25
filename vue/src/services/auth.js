import api from './api'

export async function login(username, password) {
  return await api.post('/auth/login', { username, password })
}

export async function logout() {
  return await api.post('/auth/logout')
}

export async function refreshToken(accessToken) {
  return await api.post('/auth/refresh', { access_token: accessToken })
}

export async function getCurrentUser() {
  return await api.get('/users/me')
}

export async function updateUser(userId, data) {
  return await api.patch(`/users/${userId}`, data)
}
