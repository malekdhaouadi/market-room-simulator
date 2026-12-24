/**
 * OnboardingGuard
 * Wraps the main AppLayout outlet.
 * On first render it fetches /gamification/progress; if quiz_fait is false
 * it redirects to /onboarding. After the first successful check the result
 * is stored in sessionStorage so subsequent navigations are instant.
 */
import { useEffect, useState } from 'react'
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { getProgress } from '../../api/gamification'
import Skeleton from '../ui/Skeleton'
import useAuth from '../../context/useAuth'

const SESSION_PREFIX = 'kairo_quiz_checked_'

export default function OnboardingGuard() {
  const { pathname } = useLocation()
  const { user } = useAuth()
  // Clé propre à chaque compte : changer de compte refait la vérification
  const SESSION_KEY = `${SESSION_PREFIX}${user?.id ?? 'anonyme'}`
  const lessonRoute = pathname.startsWith('/learn/lesson/')
  const [status, setStatus] = useState(() => {
    // If we've already confirmed quiz_fait this session, skip the fetch
    return sessionStorage.getItem(SESSION_KEY) === '1' ? 'ok' : 'loading'
  })

  useEffect(() => {
    if (status !== 'loading') return
    let cancelled = false

    getProgress()
      .then(prog => {
        if (cancelled) return
        if (prog.quiz_fait) {
          sessionStorage.setItem(SESSION_KEY, '1')
          setStatus('ok')
        } else {
          setStatus('redirect')
        }
      })
      .catch(() => {
        if (!cancelled) setStatus('ok') // fail open — don't block the app
      })

    return () => { cancelled = true }
  }, [status])

  if (status === 'loading') {
    return (
      <div style={lessonRoute
        ? { minHeight: '100dvh', display: 'grid', placeItems: 'center', background: 'var(--bg)' }
        : { padding: 32, maxWidth: 480 }}>
        <Skeleton lines={3} />
      </div>
    )
  }

  if (status === 'redirect') return <Navigate to="/onboarding" replace />

  return <Outlet />
}
