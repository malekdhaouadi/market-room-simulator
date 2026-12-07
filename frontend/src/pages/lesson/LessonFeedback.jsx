import { useEffect, useRef } from 'react'
import { ArrowRight, CheckCircle2, XCircle } from 'lucide-react'
import { formatCorrection } from './steps/stepUtils'

export default function LessonFeedback({ step, feedback, onContinue }) {
  const continueRef = useRef(null)
  useEffect(() => {
    continueRef.current?.focus()
  }, [])
  if (!feedback) return null
  const Icon = feedback.correct ? CheckCircle2 : XCircle
  const correction = formatCorrection(step, feedback.correction)

  return (
    <section
      className={`lesson-feedback${feedback.correct ? ' is-correct' : ' is-wrong'}`}
      role="status"
      aria-live="polite"
    >
      <div className="lesson-feedback-inner">
        <div className="lesson-feedback-heading">
          <Icon size={24} aria-hidden="true" />
          <strong>{feedback.correct ? feedback.praise : 'Pas tout à fait'}</strong>
        </div>
        {!feedback.correct && (
          <div className="lesson-correction">
            <p><strong>La bonne réponse :</strong> {correction}</p>
            <p>{feedback.explication}</p>
          </div>
        )}
        <button ref={continueRef} type="button" className="btn btn-primary" onClick={onContinue}>
          Continuer <ArrowRight size={16} aria-hidden="true" />
        </button>
      </div>
    </section>
  )
}
