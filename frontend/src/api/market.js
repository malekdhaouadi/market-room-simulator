import client from './client'

export async function assets() {
  const { data } = await client.get('/market/assets')
  return data
}

export async function quote(symbole) {
  const { data } = await client.get(`/market/assets/${encodeURIComponent(symbole)}/quote`)
  return data
}

export async function history(symbole, period = '1mo') {
  const { data } = await client.get(`/market/assets/${encodeURIComponent(symbole)}/history`, {
    params: { period },
  })
  return data
}

export async function indicators(symbole, period = '6mo') {
  const { data } = await client.get(`/market/assets/${encodeURIComponent(symbole)}/indicators`, {
    params: { period },
  })
  return data
}
