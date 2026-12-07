/**
 * ObIntro – mascot welcome screen with typewriter speech bubble.
 */
import manifest from '../../animations/sprites.manifest.json'
import useTypewriter from './useTypewriter'

const SPEECH = 'Bienvenue sur Kairo ! 10 questions pour trouver ton niveau.'
const CAPITAL_MSG = 'Capital de départ : 5 000 € virtuels.'

export default function ObIntro({ onStart }) {
  const typed = useTypewriter(SPEECH, 28)
  const avatarEntry = manifest['avatar-ai']

  return (
    <div className="ob-slide" style={{ gap: 32 }}>
      <div className="ob-mascot-wrap">
        {avatarEntry && (
          <img
            src={avatarEntry.src}
            alt="Kai, mascotte Kairo"
            width={120}
            height={120}
            style={{ borderRadius: '50%', objectFit: 'contain' }}
          />
        )}
        <span className="ob-mascot-name">Kai · Assistant Kairo</span>
        <div className="ob-bubble" aria-live="polite">
          {typed}
          {typed.length < SPEECH.length && (
            <span aria-hidden="true" style={{ opacity: 0.6 }}>|</span>
          )}
        </div>
      </div>

      <p style={{ fontSize: 13, opacity: 0.65 }}>{CAPITAL_MSG}</p>

      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 14, width: '100%' }}>
        <button
          type="button"
          className="ob-btn ob-btn-primary"
          onClick={onStart}
        >
          Commencer
        </button>
        <a href="/" className="ob-skip-link">
          Passer pour l&apos;instant
        </a>
      </div>
    </div>
  )
}
