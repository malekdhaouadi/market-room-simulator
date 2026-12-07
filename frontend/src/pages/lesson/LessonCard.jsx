import { Sparkles } from 'lucide-react'
import manifest from '../../animations/sprites.manifest.json'
import VisualChart from './steps/VisualChart'

const KAI_AVATAR = manifest['avatar-ai']

export default function LessonCard({ step }) {
  return (
    <article className="lesson-card-content">
      <div className="lesson-card-heading">
        <span className="lesson-eyebrow"><Sparkles size={15} aria-hidden="true" /> À découvrir</span>
        <h1>{step.titre}</h1>
      </div>
      <p className="lesson-card-text">{step.texte}</p>
      {step.exemple && (
        <aside className="lesson-example">
          <strong>Exemple</strong>
          <p>{step.exemple}</p>
        </aside>
      )}
      {step.visuel && <div className="lesson-visual"><VisualChart visuel={step.visuel} /></div>}
      <div className="lesson-kai">
        <img src={KAI_AVATAR.src} alt="" aria-hidden="true" />
        <p>{step.kai || 'On avance pas à pas : prends le temps de comprendre.'}</p>
      </div>
    </article>
  )
}
