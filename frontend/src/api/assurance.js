import client from './client'

export async function assures() {
  const { data } = await client.get('/assurance/assures')
  return data
}

export async function createAssure(payload) {
  const { data } = await client.post('/assurance/assures', payload)
  return data
}

export async function contrats() {
  const { data } = await client.get('/assurance/contrats')
  return data
}

export async function createContrat(payload) {
  const { data } = await client.post('/assurance/contrats', payload)
  return data
}

export async function simuler(payload) {
  const { data } = await client.post('/assurance/simuler', payload)
  return data
}

export async function declareSinistre(contratId, payload) {
  const { data } = await client.post(`/assurance/contrats/${contratId}/sinistres`, payload)
  return data
}

export async function sinistres(contratId) {
  const { data } = await client.get(`/assurance/contrats/${contratId}/sinistres`)
  return data
}

export async function setSinistreStatut(sinistreId, statut) {
  const { data } = await client.patch(`/assurance/sinistres/${sinistreId}/statut`, { statut })
  return data
}

export async function rentabilite(contratId) {
  const { data } = await client.get(`/assurance/contrats/${contratId}/rentabilite`)
  return data
}

export async function stats() {
  const { data } = await client.get('/assurance/stats')
  return data
}

export async function provisionnement() {
  const { data } = await client.get('/assurance/provisionnement')
  return data
}
