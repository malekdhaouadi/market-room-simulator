import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { extractError } from '../api/errors'
import VideoBackground from '../components/auth/VideoBackground'
import Card from '../components/ui/Card'
import ErrorState from '../components/ui/ErrorState'
import useAuth from '../context/useAuth'
import './auth.css'

function validEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)
}

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    if (name.trim().length < 2) return setError('Le nom doit contenir au moins 2 caractères.')
    if (!validEmail(email)) return setError('Saisissez une adresse e-mail valide.')
    if (password.length < 8 || password.length > 72) {
      return setError('Le mot de passe doit contenir entre 8 et 72 caractères.')
    }
    if (password !== confirmation) return setError('Les deux mots de passe ne correspondent pas.')
    setSubmitting(true)
    try {
      await register(name.trim(), email, password)
      navigate('/login?registered=1', { replace: true })
    } catch (requestError) {
      setError(requestError.response?.status === 409
        ? 'Cette adresse e-mail est déjà utilisée.'
        : extractError(requestError))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-intro">
        <div>
          <span className="auth-logo-pill">
            <img className="auth-logo" src="/logo.jpg" alt="Kairo" />
          </span>
          <h1>KAIRO.</h1>
          <span className="auth-kicker">PLATEFORME D’INTELLIGENCE D’INVESTISSEMENT</span>
          <ul>
            <li>Un capital virtuel pour découvrir le passage d'ordres.</li>
            <li>Des outils de suivi adaptés à l'analyse financière.</li>
            <li>Une plateforme réservée à l'apprentissage.</li>
          </ul>
        </div>
      </section>
      <section className="auth-form-side">
        <VideoBackground />
        <Card title="Créer un compte" className="auth-card">
          <p className="auth-card-subtitle">Rejoignez la plateforme Kairo</p>
          <form className="auth-form" onSubmit={handleSubmit} noValidate>
            {error && <ErrorState message={error} />}
            <label>
              Nom
              <input autoComplete="name" value={name} onChange={(event) => setName(event.target.value)} required />
            </label>
            <label>
              Adresse e-mail
              <input
                autoComplete="email"
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </label>
            <label>
              Mot de passe
              <input
                autoComplete="new-password"
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                minLength={8}
                maxLength={72}
                required
              />
            </label>
            <label>
              Confirmer le mot de passe
              <input
                autoComplete="new-password"
                type="password"
                value={confirmation}
                onChange={(event) => setConfirmation(event.target.value)}
                required
              />
            </label>
            <button className="btn btn-primary auth-submit" type="submit" disabled={submitting}>
              {submitting ? 'Création…' : 'Créer mon compte'}
            </button>
          </form>
          <p className="auth-switch">Déjà inscrit ? <Link to="/login">Se connecter</Link></p>
        </Card>
        <p className="auth-disclaimer">Plateforme pédagogique : aucune transaction réelle.</p>
        <p className="auth-market-note">DONNÉES DE MARCHÉ DIFFÉRÉES · SIMULATION PÉDAGOGIQUE</p>
      </section>
    </main>
  )
}
