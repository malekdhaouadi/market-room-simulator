import client from './client'

export async function banks() {
  const { data } = await client.get('/stress/banks')
  return data
}

export async function scenarios() {
  const { data } = await client.get('/stress/scenarios')
  return data
}

export async function run(banqueId, scenarioId) {
  const { data } = await client.post('/stress/run', null, {
    params: { banque_id: banqueId, scenario_id: scenarioId },
  })
  return data
}

export async function compare(scenarioId, banqueAId, banqueBId) {
  const { data } = await client.post('/stress/compare', null, {
    params: { scenario_id: scenarioId, banque_a_id: banqueAId, banque_b_id: banqueBId },
  })
  return data
}

export async function history(limit = 20) {
  const { data } = await client.get('/stress/history', { params: { limit } })
  return data
}
