import { useState } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import VideoBackground from '../components/auth/VideoBackground'
import Card from '../components/ui/Card'
import ErrorState from '../components/ui/ErrorState'
import Skeleton from '../components/ui/Skeleton'
import useAuth from '../context/useAuth'
import { extractError } from '../api/errors'
import './auth.css'

function validEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)
}

export default function Login() {
  const { login, loading, token } = useAuth()
  const navigate = useNavigate()
  const [search] = useSearchParams()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(search.get('expired') === '1' ? 'Session expirée' : '')
  const [submitting, setSubmitting] = useState(false)

  if (loading) return <main className="auth-loading"><Skeleton lines={4} /></main>
  if (token) return <Navigate to="/" replace />

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    if (!validEmail(email)) return setError('Saisissez une adresse e-mail valide.')
    if (password.length < 8 || password.length > 72) {
      return setError('Le mot de passe doit contenir entre 8 et 72 caractères.')
    }
    setSubmitting(true)
    try {
      await login(email, password)
      navigate('/', { replace: true })
    } catch (requestError) {
      const status = requestError.response?.status
      setError(status === 401
        ? 'Adresse e-mail ou mot de passe incorrect.'
        : status === 403
          ? 'Ce compte est désactivé. Contactez un administrateur.'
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
            <li>Simulez des ordres et suivez votre portefeuille virtuel.</li>
            <li>Analysez les marchés avec des outils de risque et d'intelligence artificielle.</li>
            <li>Explorez des scénarios de stress et des modèles d'assurance.</li>
          </ul>
        </div>
      </section>
      <section className="auth-form-side">
        <VideoBackground />
        <Card title="Connexion" className="auth-card">
          <p className="auth-card-subtitle">Accédez à votre espace Kairo</p>
          <form className="auth-form" onSubmit={handleSubmit} noValidate>
            {error && <ErrorState message={error} />}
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
                autoComplete="current-password"
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </label>
            <button className="btn btn-primary auth-submit" type="submit" disabled={submitting}>
              {submitting ? 'Connexion…' : 'Se connecter'}
            </button>
          </form>
          <p className="auth-switch">Pas encore de compte ? <Link to="/register">Créer un compte</Link></p>
        </Card>
        <p className="auth-disclaimer">Plateforme pédagogique : aucune transaction réelle.</p>
        <p className="auth-market-note">DONNÉES DE MARCHÉ DIFFÉRÉES · SIMULATION PÉDAGOGIQUE</p>
      </section>
    </main>
  )
}
