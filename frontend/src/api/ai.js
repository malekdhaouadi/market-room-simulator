import client from './client'

export async function predict(symbole, retrain = false) {
  const { data } = await client.get(`/ai/predict/${encodeURIComponent(symbole)}`, {
    params: { retrain },
  })
  return data
}

export async function history(symbole, limit = 10) {
  const { data } = await client.get(`/ai/history/${encodeURIComponent(symbole)}`, {
    params: { limit },
  })
  return data
}

export async function globalImportance(symbole, nSamples = 100) {
  const { data } = await client.get(`/ai/global-importance/${encodeURIComponent(symbole)}`, {
    params: { n_samples: nSamples },
  })
  return data
}

export async function invalidateCache(symbole) {
  const { data } = await client.post('/ai/cache/invalidate', null, {
    params: symbole ? { symbole } : {},
  })
  return data
}
