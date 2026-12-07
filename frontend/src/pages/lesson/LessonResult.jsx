import { useEffect, useState } from 'react'
import { ArrowLeft, Crown, PackageOpen, RotateCcw, Star, Trophy } from 'lucide-react'
import Confetti from '../../animations/Confetti'
import useReducedMotion from '../../animations/useReducedMotion'

function useCountUp(target, reduced) {
  const [value, setValue] = useState(0)

  useEffect(() => {
    if (reduced) return undefined
    let frame
    const start = performance.now()
    function tick(now) {
      const progress = Math.min((now - start) / 900, 1)
      setValue(Math.round(target * progress))
      if (progress < 1) frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame)
  }, [target, reduced])

  return reduced ? target : value
}

export default function LessonResult({
  passed,
  boss,
  world,
  score,
  total,
  seuil = 66,
  xp,
  stars,
  missed,
  chest,
  onReplay,
  onReturn,
}) {
  const reduced = useReducedMotion()
  const count = useCountUp(xp, reduced)

  return (
    <section className={`lesson-result${boss ? ' is-boss-result' : ''}${passed ? ' is-passed' : ' is-failed'}`}>
      {passed && !reduced && <Confetti origin={{ x: window.innerWidth / 2, y: window.innerHeight * 0.3 }} count={48} />}
      <section className="lesson-result-card" aria-live="polite">
        {boss && <Crown size={30} aria-hidden="true" className="lesson-result-crown" />}
        <div className="lesson-result-icon">
          {passed ? <Trophy size={30} aria-hidden="true" /> : <RotateCcw size={30} aria-hidden="true" />}
        </div>
        <p className="lesson-eyebrow">{boss ? `Épreuve du monde ${world}` : 'Leçon'}</p>
        <h1>{passed ? (boss ? 'Épreuve réussie !' : 'Bien joué !') : 'Presque !'}</h1>
        <p className="lesson-result-score">Score : <strong>{score}/{total}</strong></p>
        {passed ? (
          <>
            <div className="lesson-stars" aria-label={`${stars} étoile${stars > 1 ? 's' : ''}`}>
              {[1, 2, 3].map((star) => (
                <Star
                  key={star}
                  size={38}
                  fill={star <= stars ? 'currentColor' : 'none'}
                  aria-hidden="true"
                  className={star <= stars ? 'is-earned' : ''}
                  style={{ animationDelay: reduced ? '0ms' : `${(star - 1) * 180}ms` }}
                />
              ))}
            </div>
            <p className="lesson-result-xp"><span className="num">+{count}</span> XP</p>
            {missed.length > 0 && (
              <details className="lesson-missed">
                <summary>Revoir les réponses à approfondir ({missed.length})</summary>
                <div className="lesson-missed-list">
                  {missed.map((item, index) => (
                    <article key={`${item.enonce}-${index}`}>
                      <strong>{item.enonce}</strong>
                      <p><b>Réponse :</b> {item.correction}</p>
                      <p>{item.explication}</p>
                    </article>
                  ))}
                </div>
              </details>
            )}
            {chest && (
              <aside className="lesson-chest">
                <PackageOpen size={22} aria-hidden="true" />
                <p><strong>Un palier de capital t’attend.</strong><br />Retrouve ton coffre sur la carte de formation.</p>
              </aside>
            )}
          </>
        ) : (
          <p className="lesson-result-hint">Il te faut {Math.ceil(total * seuil / 100)} bonnes réponses pour valider cette leçon. Réessaie quand tu veux.</p>
        )}
        <div className="lesson-result-actions">
          {!passed && (
            <button type="button" className="btn btn-primary" onClick={onReplay}>
              <RotateCcw size={16} aria-hidden="true" /> Rejouer
            </button>
          )}
          <button type="button" className="btn btn-ghost" onClick={onReturn}>
            <ArrowLeft size={16} aria-hidden="true" /> Retour à la carte
          </button>
        </div>
      </section>
    </section>
  )
}
