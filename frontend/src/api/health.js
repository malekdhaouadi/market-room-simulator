import client from './client'

export async function health() {
  const { data } = await client.get('/health')
  return data
}

export async function healthDb() {
  const { data } = await client.get('/health/db')
  return data
}
