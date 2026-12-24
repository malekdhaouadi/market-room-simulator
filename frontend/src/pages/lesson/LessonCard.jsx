import { Sparkles } from 'lucide-react'
import manifest from '../../animations/sprites.manifest.json'
import VisualChart from './steps/VisualChart'

const KAI_AVATAR = manifest['avatar-ai']

// Un texte dont toutes les lignes commencent par « - » s'affiche en liste à puces
function CardText({ texte }) {
  const lignes = String(texte ?? '').split('\n').map((l) => l.trim()).filter(Boolean)
  if (lignes.length > 1 && lignes.every((l) => l.startsWith('- '))) {
    return (
      <ul className="lesson-card-text lesson-card-list">
        {lignes.map((l) => <li key={l}>{l.slice(2)}</li>)}
      </ul>
    )
  }
  return <p className="lesson-card-text">{texte}</p>
}

export default function LessonCard({ step }) {
  return (
    <article className="lesson-card-content">
      <div className="lesson-card-heading">
        <span className="lesson-eyebrow"><Sparkles size={15} aria-hidden="true" /> À découvrir</span>
        <h1>{step.titre}</h1>
      </div>
      <CardText texte={step.texte} />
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
