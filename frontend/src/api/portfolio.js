import client from './client'

export async function get() {
  const { data } = await client.get('/portfolio')
  return data
}

export async function history(period = '3mo') {
  const { data } = await client.get('/portfolio/history', { params: { period } })
  return data
}

export async function positions(includeClosed = false) {
  const { data } = await client.get('/portfolio/positions', {
    params: { include_closed: includeClosed },
  })
  return data
}

export async function setProtection(positionId, payload) {
  const { data } = await client.patch(`/portfolio/positions/${positionId}/protection`, payload)
  return data
}

export async function checkProtections() {
  const { data } = await client.post('/portfolio/check-protections')
  return data
}
