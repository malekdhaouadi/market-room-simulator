import client from './client'

export async function getProgress() {
  const { data } = await client.get('/gamification/progress')
  return data
}

export async function getLecons(parcours) {
  const { data } = await client.get(`/gamification/lecons/${parcours}`)
  return data
}

export async function getLecon(id) {
  const { data } = await client.get(`/gamification/lecon/${id}`)
  return data
}

export async function verifyLeconStep(id, etape, reponse) {
  const { data } = await client.post(`/gamification/lecon/${id}/verifier`, {
    etape,
    reponse,
  })
  return data
}

export async function completeLecon(id, reponses) {
  const { data } = await client.post(`/gamification/lecons/${id}/complete`, {
    reponses,
  })
  return data
}

export async function getBadges() {
  const { data } = await client.get('/gamification/badges')
  return data
}

export async function getApports() {
  const { data } = await client.get('/gamification/apports')
  return data
}

export async function redeemApport(code) {
  const { data } = await client.post('/gamification/apports/redeem', null, {
    params: { code },
  })
  return data
}

export async function quizInit() {
  const { data } = await client.post('/gamification/quiz/init')
  return data
}

export async function quizSubmit(reponses) {
  const { data } = await client.post('/gamification/quiz/submit', { reponses })
  return data
}

export async function getLeaderboard() {
  const { data } = await client.get('/gamification/leaderboard')
  return data
}
