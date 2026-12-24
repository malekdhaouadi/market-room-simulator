/**
 * ObResult – result screen shown after quiz submission.
 * Props:
 *   result   { score, score_max, niveau_attribue, xp_gagne }
 *   userId   string | number
 *   onFinish () => void
 */
import { useEffect, useRef, useState } from 'react'
import CountUp from '../../animations/CountUp'
import AvatarPicker from '../../components/gamification/AvatarPicker'
import useRewards from '../../animations/rewards/useRewards'

const NIVEAU_TO_BADGE = {
  DEBUTANT:      'DEBUTANT',
  INTERMEDIAIRE: 'INTERMEDIAIRE',
  EXPERT:        'EXPERT',
}

const NIVEAU_LABELS = {
  DEBUTANT:      'Débutant',
  INTERMEDIAIRE: 'Intermédiaire',
  EXPERT:        'Expert',
}

export default function ObResult({ result, userId, onFinish }) {
  const { celebrate } = useRewards()
  const [avatar, setAvatar] = useState(() => {
    const stored = userId ? localStorage.getItem(`kairo_avatar_${userId}`) : null
    return stored ?? 'avatar-ai'
  })

  // Fire badge celebration once on mount (le garde évite le double affichage
  // en mode développement, où React exécute les effets deux fois)
  const celebrated = useRef(false)
  useEffect(() => {
    const niveau = NIVEAU_TO_BADGE[result.niveau_attribue]
    if (niveau && !celebrated.current) {
      celebrated.current = true
      celebrate({ type: 'badge', niveau, xp: result.xp_gagne })
    }
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  function handleAvatarChange(key) {
    setAvatar(key)
    if (userId) localStorage.setItem(`kairo_avatar_${userId}`, key)
  }

  const scoreLabel = `${result.score} / ${result.score_max}`
  const niveauLabel = NIVEAU_LABELS[result.niveau_attribue] ?? result.niveau_attribue

  return (
    <div className="ob-slide">
      <div
        aria-live="assertive"
        aria-atomic="true"
        className="visually-hidden"
      >
        Résultats : {scoreLabel}. Niveau attribué : {niveauLabel}.
      </div>

      {/* Score */}
      <p className="ob-score" aria-hidden="true">
        <CountUp to={result.score} from={0} digits={0} />
        &nbsp;/&nbsp;
        <CountUp to={result.score_max} from={0} digits={0} />
      </p>

      <p style={{ fontSize: 15, fontWeight: 600, color: 'var(--soil)' }}>
        Niveau attribué&nbsp;: <strong>{niveauLabel}</strong>
      </p>

      <p className="ob-xp">+{result.xp_gagne}&nbsp;XP</p>

      <p className="ob-capital-note">
        Capital de départ&nbsp;: 5&nbsp;000&nbsp;€ virtuels
      </p>

      {/* Avatar picker */}
      <p className="ob-avatar-title">CHOISIR TON AVATAR</p>
      <AvatarPicker value={avatar} onChange={handleAvatarChange} size={72} />

      <button
        type="button"
        className="ob-btn ob-btn-primary"
        onClick={onFinish}
        style={{ marginTop: 8 }}
      >
        Commencer le parcours
      </button>
    </div>
  )
}
