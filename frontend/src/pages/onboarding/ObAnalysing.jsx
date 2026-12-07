/**
 * ObAnalysing – "Kai analyse tes réponses…" screen shown while the API call
 * is in flight. The minimum display time (MIN_DISPLAY_MS) is enforced by the
 * parent (Onboarding.jsx); this component is purely visual.
 */
import SpriteAnimation from '../../animations/SpriteAnimation'

const MIN_DISPLAY_MS = 1200

export default function ObAnalysing() {
  return (
    <div className="ob-slide">
      <div className="ob-analyse">
        <SpriteAnimation
          sprite="ai-brain"
          mode="loop"
          fps={9}
          endFrame={6}
          size={140}
          alt="Analyse en cours"
        />
        <p style={{ fontSize: 15, opacity: 0.85 }}>
          Kai analyse tes réponses&hellip;
        </p>
      </div>
    </div>
  )
}

export { MIN_DISPLAY_MS }
