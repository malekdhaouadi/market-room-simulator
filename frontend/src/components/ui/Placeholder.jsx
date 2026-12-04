import { Construction } from 'lucide-react'

export default function Placeholder({ title }) {
  return (
    <div className="page-placeholder">
      <h1>{title}</h1>
      <section className="placeholder-panel">
        <Construction size={20} aria-hidden="true" />
        <div>
          <h2>Section en préparation</h2>
          <p>Les données et les outils de cette section seront disponibles prochainement.</p>
        </div>
      </section>
    </div>
  )
}
