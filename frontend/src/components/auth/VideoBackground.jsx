import { useEffect, useState } from 'react'

const REDUCED_MOTION_QUERY = '(prefers-reduced-motion: reduce)'

/**
 * VideoBackground – fixed full-viewport video veil.
 *
 * Props:
 *   src   – path to the video file (default /VideoLogin.mp4)
 *   veil  – opacity strength 0-1 of the dark java overlay (default 0.45)
 *
 * Falls back to a plain var(--cream) fill when:
 *   • the video errors
 *   • prefers-reduced-motion is set
 */
export default function VideoBackground({ src = '/VideoLogin.mp4', veil = 0.45 }) {
  const [failed, setFailed] = useState(false)
  const [reduced, setReduced] = useState(
    () => typeof window !== 'undefined' && window.matchMedia(REDUCED_MOTION_QUERY).matches,
  )

  useEffect(() => {
    const mql = window.matchMedia(REDUCED_MOTION_QUERY)
    const handler = (e) => setReduced(e.matches)
    mql.addEventListener('change', handler)
    return () => mql.removeEventListener('change', handler)
  }, [])

  if (failed || reduced) {
    return <div className="auth-video-background is-fallback" aria-hidden="true" />
  }

  return (
    <div className="auth-video-background" aria-hidden="true">
      <video
        src={src}
        autoPlay
        loop
        muted
        playsInline
        preload="auto"
        poster=""
        tabIndex={-1}
        onError={() => setFailed(true)}
      />
      <div className="auth-video-overlay" style={{ opacity: veil }} />
      <div className="auth-video-tint" />
      <div className="auth-video-left-fade" />
      <div className="auth-video-bottom-shade" />
    </div>
  )
}
