import { useEffect, useState } from 'react'

const reducedMotionQuery = '(prefers-reduced-motion: reduce)'

export default function VideoBackground() {
  const [failed, setFailed] = useState(false)
  const [reducedMotion, setReducedMotion] = useState(
    () => typeof window !== 'undefined' && window.matchMedia(reducedMotionQuery).matches,
  )

  useEffect(() => {
    const preference = window.matchMedia(reducedMotionQuery)
    const updatePreference = () => setReducedMotion(preference.matches)
    preference.addEventListener('change', updatePreference)
    return () => preference.removeEventListener('change', updatePreference)
  }, [])

  if (failed || reducedMotion) {
    return <div className="auth-video-background is-fallback" aria-hidden="true" />
  }

  return (
    <div className="auth-video-background" aria-hidden="true">
      <video
        src="/VideoLogin.mp4"
        autoPlay
        loop
        muted
        playsInline
        preload="auto"
        poster=""
        tabIndex={-1}
        onError={() => setFailed(true)}
      />
      <div className="auth-video-overlay" />
      <div className="auth-video-tint" />
      <div className="auth-video-left-fade" />
      <div className="auth-video-bottom-shade" />
    </div>
  )
}
