/**
 * ObQuestion – single question screen.
 * Props:
 *   question       { id, question, options, palier }
 *   index          0-based question index
 *   total          total question count
 *   selected       chosen option index or null
 *   onSelect       (optionIndex) => void
 *   onBack         () => void  (null on first question)
 *   onNext         () => void
 *   leaving        boolean – trigger exit animation
 */
import { useEffect } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'

const PALIER_LABELS = { 1: 'Palier 1/3 · facile', 2: 'Palier 2/3 · intermédiaire', 3: 'Palier 3/3 · expert' }
const KEYS = ['1', '2', '3', '4']

export default function ObQuestion({
  question, index, total, selected, onSelect, onBack, onNext, leaving,
}) {
  // Keyboard shortcuts 1–4 and Enter
  useEffect(() => {
    function handler(e) {
      if (KEYS.includes(e.key)) {
        const idx = Number(e.key) - 1
        if (idx < question.options.length) onSelect(idx)
      }
      if (e.key === 'Enter' && selected !== null) onNext()
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [question, selected, onSelect, onNext])

  return (
    <div className={`ob-slide${leaving ? ' is-leaving' : ''}`}>
      {/* Progress bar */}
      <div className="ob-progress" role="progressbar" aria-valuenow={index + 1} aria-valuemax={total} aria-label="Progression du quiz">
        {Array.from({ length: total }, (_, i) => (
          <div key={i} className="ob-seg">
            <div className={`ob-seg-fill${i <= index ? ' is-done' : ''}`} />
          </div>
        ))}
      </div>

      {/* Meta */}
      <p className="ob-palier">{PALIER_LABELS[question.palier] ?? `Question ${index + 1}`}</p>

      {/* Question text */}
      <p className="ob-question-text">{question.question}</p>

      {/* Options */}
      <div className="ob-options" role="group" aria-label="Options de réponse">
        {question.options.map((opt, i) => (
          <button
            key={i}
            type="button"
            className={`ob-option${selected === i ? ' is-selected' : ''}`}
            onClick={() => onSelect(i)}
            aria-pressed={selected === i}
          >
            <span className="ob-option-kbd" aria-hidden="true">{i + 1}</span>
            {opt}
          </button>
        ))}
      </div>

      {/* Nav row */}
      <div className="ob-nav">
        {onBack ? (
          <button type="button" className="ob-btn ob-btn-ghost" onClick={onBack}>
            <ChevronLeft size={16} aria-hidden="true" />
            Retour
          </button>
        ) : <span />}

        <span style={{ fontSize: 12, opacity: 0.5 }}>
          {index + 1} / {total}
        </span>

        <button
          type="button"
          className="ob-btn"
          disabled={selected === null}
          onClick={onNext}
        >
          {index === total - 1 ? 'Valider' : 'Suivant'}
          <ChevronRight size={16} aria-hidden="true" />
        </button>
      </div>
    </div>
  )
}
