import client from './client'

export async function login(email, motDePasse) {
  const body = new URLSearchParams({ username: email, password: motDePasse })
  const { data } = await client.post('/auth/login', body, {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  })
  return data
}

export async function register(nom, email, motDePasse) {
  const { data } = await client.post('/auth/register', {
    nom,
    email,
    mot_de_passe: motDePasse,
  })
  return data
}

export async function me() {
  const { data } = await client.get('/auth/me')
  return data
}
