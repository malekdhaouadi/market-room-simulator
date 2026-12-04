import { Inbox } from 'lucide-react'

export default function EmptyState({ title = 'Aucune donnée', description, action }) {
  return (
    <div className="state-box">
      <Inbox size={20} aria-hidden="true" />
      <strong>{title}</strong>
      {description && <p>{description}</p>}
      {action}
    </div>
  )
}
