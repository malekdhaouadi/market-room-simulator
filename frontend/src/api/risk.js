import client from './client'

export async function metrics(lookbackDays = 60) {
  const { data } = await client.get('/risk/metrics', { params: { lookback_days: lookbackDays } })
  return data
}
