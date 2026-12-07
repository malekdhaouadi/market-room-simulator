import { useEffect, useRef } from 'react'
import { Crown, Heart, X } from 'lucide-react'
import manifest from '../../animations/sprites.manifest.json'
import LessonCard from './LessonCard'
import LessonFeedback from './LessonFeedback'
import LessonQuestion from './LessonQuestion'
import VisualChart from './steps/VisualChart'
import { QUESTION_TYPES } from './steps/stepUtils'
import { isAnswerValid } from './lessonSessionUtils'

const KAI_AVATAR = manifest['avatar-ai']

export default function LessonPlayView({
  lesson,
  sequence,
  cursor,
  progress,
  hearts,
  combo,
  intro,
  started,
  screen,
  currentStepIndex,
  step,
  currentAnswer,
  feedback,
  busy,
  confirmExit,
  onExit,
  onStart,
  onRestart,
  onDraftChange,
  onVerify,
  onAdvance,
  onCancelExit,
  onReturn,
}) {
  const cancelExitRef = useRef(null)
  const isQuestion = step && QUESTION_TYPES.has(step.type)
  const world = lesson.parcours === 'DEBUTANT' ? 1 : lesson.parcours === 'INTERMEDIAIRE' ? 2 : 3

  useEffect(() => {
    if (confirmExit) cancelExitRef.current?.focus()
  }, [confirmExit])

  return (
    <main className={`lesson-shell${lesson.boss ? ' is-boss' : ''}`}>
      <header className="lesson-topbar">
        <button type="button" className="lesson-exit" aria-label="Quitter la leçon" onClick={onExit}>
          <X size={21} aria-hidden="true" />
        </button>
        <div className="lesson-progress-wrap">
          <div className="lesson-progress-segments" role="progressbar" aria-label="Progression de la leçon" aria-valuenow={Math.round(progress * 100)} aria-valuemin="0" aria-valuemax="100">
            {sequence.map((stepIndex, index) => (
              <span key={`${stepIndex}-${index}`} style={{ '--segment-progress': index < cursor ? 1 : 0 }} />
            ))}
          </div>
          <span className="lesson-name">{lesson.titre}</span>
        </div>
        <div className="lesson-hearts" role="img" aria-label={`${hearts} cœurs restants`}>
          {[0, 1, 2].map((heart) => (
            <Heart key={heart} size={20} aria-hidden="true" className={heart < hearts ? 'is-full' : 'is-empty'} />
          ))}
        </div>
        <div className={`lesson-combo${combo >= 3 ? ' is-popping' : ''}`} aria-live="polite">
          {combo >= 3 ? `Série de ${combo} !` : `${combo} série`}
        </div>
      </header>

      {intro && !started ? (
        <section className="lesson-boss-intro">
          <Crown size={48} aria-hidden="true" />
          <p className="lesson-eyebrow">Monde {world}</p>
          <h1>Épreuve du monde {world}</h1>
          <p>{intro.texte}</p>
          <button type="button" className="btn btn-primary lesson-continue" onClick={onStart}>Commencer l’épreuve</button>
        </section>
      ) : screen === 'hearts' ? (
        <section className="lesson-hearts-empty">
          <img src={KAI_AVATAR.src} alt="" aria-hidden="true" />
          <h1>Plus de cœurs</h1>
          <p>Relis les cartes et réessaie.</p>
          <button type="button" className="btn btn-primary" onClick={onRestart}>Recommencer</button>
        </section>
      ) : (
        <>
          <div className={`lesson-stage${feedback ? ' has-feedback' : ''}`} key={`${currentStepIndex}-${cursor}`}>
            <div className="lesson-main-card">
              {step?.type === 'carte' ? (
                <LessonCard step={step} />
              ) : (
                <>
                  {step?.visuel && <div className="lesson-visual"><VisualChart visuel={step.visuel} /></div>}
                  <LessonQuestion step={step} value={currentAnswer} onChange={onDraftChange} />
                </>
              )}
              {!feedback && (
                <div className="lesson-card-actions">
                  <button
                    type="button"
                    className="btn btn-primary lesson-continue"
                    disabled={busy || (isQuestion && !isAnswerValid(step, currentAnswer))}
                    onClick={isQuestion ? onVerify : onAdvance}
                  >
                    {busy ? (isQuestion ? 'Vérification…' : 'Validation…') : (isQuestion ? 'Vérifier' : 'Continuer')}
                  </button>
                  {isQuestion && <span className="lesson-key-hint">Appuie sur Entrée pour vérifier</span>}
                </div>
              )}
            </div>
          </div>
          {feedback && step && <LessonFeedback step={step} feedback={feedback} onContinue={onAdvance} />}
        </>
      )}

      {confirmExit && (
        <div className="lesson-dialog-backdrop" role="presentation">
          <section className="lesson-dialog" role="dialog" aria-modal="true" aria-labelledby="lesson-exit-title">
            <h2 id="lesson-exit-title">Quitter la leçon ?</h2>
            <p>Ta progression de cette tentative sera perdue.</p>
            <div>
              <button ref={cancelExitRef} type="button" className="btn btn-ghost" onClick={onCancelExit}>Continuer la leçon</button>
              <button type="button" className="btn btn-primary" onClick={onReturn}>Quitter</button>
            </div>
          </section>
        </div>
      )}
    </main>
  )
}
