import client from './client'

export async function create(payload) {
  const { data } = await client.post('/orders', payload)
  return data
}

export async function list(statut) {
  const { data } = await client.get('/orders', { params: statut ? { statut } : {} })
  return data
}

export async function get(orderId) {
  const { data } = await client.get(`/orders/${orderId}`)
  return data
}

export async function cancel(orderId) {
  const { data } = await client.delete(`/orders/${orderId}`)
  return data
}

export async function checkPending() {
  const { data } = await client.post('/orders/check-pending')
  return data
}
