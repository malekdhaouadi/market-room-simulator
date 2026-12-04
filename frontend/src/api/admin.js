import client from './client'

export async function users() {
  const { data } = await client.get('/admin/users')
  return data
}

export async function setRole(userId, role) {
  const { data } = await client.patch(`/admin/users/${userId}/role`, { role })
  return data
}

export async function setStatus(userId, actif) {
  const { data } = await client.patch(`/admin/users/${userId}/status`, { actif })
  return data
}

export async function deleteUser(userId) {
  const { data } = await client.delete(`/admin/users/${userId}`)
  return data
}

export async function stats() {
  const { data } = await client.get('/admin/stats')
  return data
}

export async function activity(limit = 50) {
  const { data } = await client.get('/admin/activity', { params: { limit } })
  return data
}
